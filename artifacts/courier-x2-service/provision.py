"""Add the SIP endpoint 6012 to Asterisk and keep its password private.

The password goes to a new file with mode 0600 (O_EXCL, no symbolic link
followed) in a directory with mode 0700: COURIER_X2_SECRET_DIR, or
/root/courier-x2-service by default. start.sh reads it from there
(sip-password). It does not go to /tmp. The backup of pjsip.conf keeps the
mode of the original, because it contains the SIP passwords too.
"""
import os
from pathlib import Path
import secrets, subprocess


def write_private(path, text, mode=0o600):
    """Write text to a new file with mode (0600 by default).

    The file must not exist already (O_EXCL). A symbolic link at path is not
    followed (O_NOFOLLOW).
    """
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, 'w') as handle:
        handle.write(text)
    os.chmod(path, mode)


secret_dir = Path(os.environ.get('COURIER_X2_SECRET_DIR', '/root/courier-x2-service'))
secret_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
os.chmod(secret_dir, 0o700)
p=Path('/etc/asterisk/pjsip.conf')
s=p.read_text()
if '[6012]' in s: raise SystemExit('6012 already exists; abort')
password=secrets.token_hex(20)
s+='\n; Dedicated Courier x2 activation test\n[6012](endpoint-modem)\nauth=auth6012\naors=6012\ncallerid=Courier x2 activation <6012>\n[auth6012](auth-userpass)\nusername=6012\npassword='+password+'\n[6012](aor-single-reg)\n'
write_private('/etc/asterisk/pjsip.conf.courier-x2-backup', p.read_text(), p.stat().st_mode & 0o7777)
p.write_text(s)
write_private(secret_dir / 'sip-password', password)
subprocess.run(['asterisk','-rx','pjsip reload'],check=True)
subprocess.run(['asterisk','-rx','database put MODEMEXT 6012 1'],check=True)
