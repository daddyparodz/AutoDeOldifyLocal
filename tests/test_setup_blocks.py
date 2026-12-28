"""Run only isolated setup blocks with synthetic executables and files.

No package manager, network, real Conda installer, repository clone, or model is run.
"""
import os
from pathlib import Path
import tempfile
import unittest
import subprocess
import hashlib

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / 'setup.sh').read_text()
MODEL_SHA = '3f750246fa220529323b85a8905f9b49c0e5d427099185334d048fb5b5e22477'
COMPLETE = b'synthetic complete fixture\n'
PARTIAL = b'synthetic partial fixture\n'
SYNTHETIC_SHA = hashlib.sha256(COMPLETE).hexdigest()


def block(start, end):
    return SCRIPT.split(start, 1)[1].split(end, 1)[0]


class SetupBlocks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.home = self.root / 'home'
        self.home.mkdir()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), PATH=str(self.bin) + ':/usr/bin:/bin',
                        FIXTURE_LOG=str(self.root / 'calls'),
                        FIXTURE_ENV_EXISTS='yes', FIXTURE_CURL_MODE='good')
        self.p = self.root / 'models/ColorizeArtistic_gen.pth'
        self.p.parent.mkdir()
        self.fake('sudo', 'echo unexpected-sudo >> "$FIXTURE_LOG"; exit 91')
        self.fake('curl', '''echo curl >> "$FIXTURE_LOG"
while [ "$#" -gt 0 ]; do
    if [ "$1" = "-o" ] || [ "$1" = "--output" ]; then shift; target=$1; fi
    shift
done
: "${target:?fixture requires explicit target}"
case "$FIXTURE_CURL_MODE" in
    interrupted) printf 'synthetic partial fixture\n' > "$target"; exit 7;;
    wrong) printf 'synthetic partial fixture\n' > "$target";;
    good) printf 'synthetic complete fixture\n' > "$target";;
    *) exit 92;;
esac''')
        conda = self.home / 'miniconda3/bin/conda'
        conda.parent.mkdir(parents=True)
        self.executable(conda, '''case "$*" in
    "info --envs")
        printf '# conda environments:\nbase /fixture/base\n'
        if [ "$FIXTURE_ENV_EXISTS" = yes ]; then printf 'deoldify /fixture/deoldify\n'; else printf 'deoldify-old /fixture/deoldify-old\n'; fi;;
    "env create -f environment.yml")
        echo env-create >> "$FIXTURE_LOG"
        if [ "$FIXTURE_ENV_EXISTS" = yes ]; then exit 8; fi;;
    *) echo unexpected-conda >> "$FIXTURE_LOG"; exit 93;;
esac''')
        self.executable(self.root / 'Miniconda3-latest-Linux-x86_64.sh',
                        'echo unexpected-installer >> "$FIXTURE_LOG"; exit 94')

    def tearDown(self):
        self.temp.cleanup()

    def executable(self, path, body):
        path.write_text('#!/bin/bash\nset -eu\n' + body + '\n')
        path.chmod(0o700)

    def fake(self, name, body):
        self.executable(self.bin / name, body)

    def run_block(self, start, end, env=None, prefix=''):
        source = block(start, end)
        # Work only on these inert, bounded blocks, not the installer as a whole.
        self.assertNotIn('apt ', source)
        source = source.replace(MODEL_SHA, SYNTHETIC_SHA)
        return subprocess.run(['bash', '-c', 'set -euo pipefail\n' + prefix + '\n' + source],
                              cwd=self.root, env=env or self.env, capture_output=True, text=True)

    def calls(self):
        path = self.root / 'calls'
        return path.read_text().splitlines() if path.exists() else []

    def model(self, mode='good'):
        return self.run_block('# Download the model file', '# Print the contents of the instructions file',
                              self.env | {'FIXTURE_CURL_MODE': mode})

    def test_existing_conda_does_not_run_installer(self):
        result = self.run_block('# Download and install Miniconda', '# Update PATH and initialize conda')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])

    def test_existing_exact_environment_is_reused(self):
        result = self.run_block('# Create the conda environment', '# Install Jupyter core',
                                prefix='CONDA="$HOME/miniconda3/bin/conda"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('env-create', self.calls())

    def test_similarly_named_environment_does_not_prevent_creation(self):
        result = self.run_block('# Create the conda environment', '# Install Jupyter core',
                                self.env | {'FIXTURE_ENV_EXISTS':'no'}, prefix='CONDA="$HOME/miniconda3/bin/conda"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['env-create'])

    def test_invalid_cached_model_is_not_silently_reused_or_overwritten(self):
        self.p.write_bytes(PARTIAL)
        self.assertNotEqual(self.model().returncode, 0)
        self.assertEqual(self.p.read_bytes(), PARTIAL)
        self.assertNotIn('curl', self.calls())

    def test_interrupted_download_leaves_no_final_or_partial_destination(self):
        self.assertNotEqual(self.model('interrupted').returncode, 0)
        self.assertFalse(self.p.exists())
        self.assertEqual(list(self.p.parent.iterdir()), [])

    def test_wrong_download_hash_is_rejected(self):
        self.assertNotEqual(self.model('wrong').returncode, 0)
        self.assertFalse(self.p.exists())
        self.assertEqual(list(self.p.parent.iterdir()), [])

    def test_valid_download_is_published_and_reused(self):
        result = self.model()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.p.read_bytes(), COMPLETE)
        self.assertEqual(list(self.p.parent.iterdir()), [self.p])
        self.assertEqual(self.model().returncode, 0)
        self.assertEqual(self.calls(), ['curl'])


if __name__ == '__main__':
    unittest.main()
