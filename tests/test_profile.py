"""Exercise both README layouts without accessing GitHub."""
import re
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from render_profile import CONTACTS, STACK_ROWS, profile_svgs


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panels = dict(profile_svgs('<g id="calendar"/>'))
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_readme_has_both_layouts_and_one_calendar(self):
        images = re.findall(r'(?:src|srcset)="assets/(profile-[^"]+\.svg)"', self.readme)
        self.assertCountEqual(images, self.panels.keys())
        calendars = [name for name, svg in self.panels.items() if 'id="calendar"' in svg]
        self.assertEqual(calendars, ["profile-content.svg"])
        for name in CONTACTS:
            self.assertRegex(self.readme,
                             rf'<a href="(?:https://|mailto:)[^"]+"><picture><source [^>]+'
                             rf'profile-contact-{name}-mobile.svg" /><img src="assets/'
                             rf'profile-contact-{name}.svg" [^>]+></picture></a>')

    def test_icons_and_paint_servers_are_local_and_unambiguous(self):
        for name, svg in self.panels.items():
            with self.subTest(panel=name):
                root = ET.fromstring(svg)
                ids = [n.get("id") for n in root.iter() if "id" in n.attrib]
                self.assertEqual(len(ids), len(set(ids)))
                refs = re.findall(r'url\(#([^)]+)\)', svg)
                for element in root.iter():
                    for key, value in element.attrib.items():
                        if key.split("}")[-1] == "href":
                            self.assertTrue(value.startswith("#"))
                            refs.append(value[1:])
                self.assertFalse(set(refs) - set(ids))

    def test_small_and_large_panels_have_the_same_content(self):
        for suffix in ("", "-mobile"):
            header = self.panels[f"profile-intro{suffix}.svg"]
            self.assertIn("prefers-reduced-motion: no-preference", header)
            stack = self.panels[f"profile-stack{suffix}.svg"]
            for label, entries in STACK_ROWS:
                self.assertIn(label, stack)
                for technology, _ in entries:
                    self.assertIn(f">{technology}</text>", stack)


if __name__ == "__main__":
    unittest.main()
