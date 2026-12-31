"""Check that Python and pip are isolated in the project environment."""

from pathlib import Path
import site
import sys
import unittest


class EnvironmentTests(unittest.TestCase):
    def test_project_environment(self):
        expected = Path(__file__).resolve().parent / ".venv"
        self.assertEqual(Path(sys.prefix).resolve(), expected)
        self.assertNotEqual(sys.prefix, sys.base_prefix)
        self.assertFalse(site.ENABLE_USER_SITE)

    def test_local_pip(self):
        import pip
        self.assertTrue(Path(pip.__file__).resolve().is_relative_to(Path(sys.prefix)))
