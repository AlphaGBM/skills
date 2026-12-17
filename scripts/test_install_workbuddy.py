import tempfile
import unittest
from pathlib import Path
from install_workbuddy import install


class InstallWorkBuddy(unittest.TestCase):
    def test_complete_package_and_existing_copy_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            target = install('alphagbm-data-news', directory)
            self.assertTrue((target / 'scripts/product-catalog.json').is_file())
            (target / 'custom.txt').write_text('keep')
            with self.assertRaises(FileExistsError):
                install('alphagbm-data-news', directory)
            self.assertEqual((target / 'custom.txt').read_text(), 'keep')

    def test_symlink_and_unknown_skill_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'alphagbm-data-news').symlink_to(Path(directory) / 'missing')
            with self.assertRaises(FileExistsError):
                install('alphagbm-data-news', directory)
            with self.assertRaises(ValueError):
                install('../outside', directory)
