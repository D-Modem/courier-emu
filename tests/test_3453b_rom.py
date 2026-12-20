"""2.1.1 runs as a 3453B through a DSP ROM read from a board.

The ROM is not distributed. Set COURIER_3453B_DSP_ROM to its path to run
these tests; without it they are skipped.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'docs/3453Bv2.1.1.zip'
ROM = os.environ.get('COURIER_3453B_DSP_ROM')

pytestmark = pytest.mark.skipif(
    not ROM, reason='set COURIER_3453B_DSP_ROM to a 3453B DSP ROM read from a board')


@pytest.fixture(scope='module')
def image(tmp_path_factory):
    directory = tmp_path_factory.mktemp('3453b')
    with zipfile.ZipFile(ARCHIVE) as archive:
        archive.extract('3453Bv2.1.1.xmf', directory)
    return directory / '3453Bv2.1.1.xmf'


def _run(image, at, instructions, *extra):
    command = [sys.executable, '-m', 'courier_emu', 'run', str(image),
               '--dsp-rom', ROM, '--board-id', '7', '--dip-preset', 'default',
               '--tick-ms', '5', '--with-dsp', '--daa-codec',
               '--frame-source', 'dsp-xf', '--instructions', str(instructions),
               '--at', at, '--summary', *extra]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True,
                               text=True, timeout=600)
    assert completed.returncode == 0, completed.stderr
    summary = json.loads(completed.stdout)
    assert summary['error'] is None
    return summary


def test_resident_downloads_through_the_rom_loader(image):
    summary = _run(image, 'ATI7', 20_000_000, '--daa-line', 'dial-tone')
    bridge = summary['dsp_bridge']
    assert bridge['error'] is None
    assert bridge['bootstrap_match']
    assert bridge['transfer_commands'] == 7544
    text = summary['serial_text']
    assert 'DSP rev                2.1.1' in text
    assert 'DAA rev                0013' in text
    assert text.endswith('OK\r\n')


def test_exchange_decodes_the_dsp_dtmf(image):
    # The DSP qualifies dial tone itself and dials with its own DTMF, which
    # the exchange decodes only at the default MCLK (Fs 7200 Hz).
    summary = _run(image, 'ATX4DT5551234', 60_000_000, '--exchange')
    exchange = summary['dsp_bridge']['exchange']
    assert exchange['dialed'] == '5551234'
    assert exchange['digits_decoded'] == '5551234'
    assert exchange['rings_delivered'] >= 1
