# Writes a sample module. Usage: module <folder> <version> [author]
module() {
  mkdir -p "$1/tests"
  cat >"$1/__manifest__.py" <<MANIFEST
{
    "name": "Sample",
    "version": "$2.1.0.0",
    "author": "${3:-Flujen}",
    "website": "https://github.com/Flujen",
    "license": "LGPL-3",
    "depends": ["base"],
    "installable": True,
}
MANIFEST
  printf 'Sample\n======\n' >"$1/README.rst"
  : >"$1/__init__.py"
  echo "from . import test_sample" >"$1/tests/__init__.py"
  cat >"$1/tests/test_sample.py" <<TEST
from odoo.tests.common import TransactionCase


class TestSample(TransactionCase):
    def test_installed(self) -> None:
        # 18.0 runs the test before marking the module as installed
        state = self.env.ref("base.module_$(basename "$1")").state
        self.assertIn(state, ("installed", "to install"))
TEST
}
