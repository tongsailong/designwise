#!/usr/bin/env python3
"""check-android-layout.py 的离线回归：每个检查项的命中与不命中。

只证明脚本能识别可机械核对的 XML 事实，不证明真实渲染或设计质量。
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "check-android-layout.py")

NS = 'xmlns:android="http://schemas.android.com/apk/res/android"'


def layout(body):
    return '<?xml version="1.0" encoding="utf-8"?>\n<LinearLayout %s ' \
           'android:layout_width="match_parent" android:layout_height="wrap_content">%s</LinearLayout>' % (NS, body)


class CheckAndroidLayoutTest(unittest.TestCase):

    def run_script(self, content, *flags):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "layout.xml")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
            proc = subprocess.run(
                [sys.executable, "-I", SCRIPT, "--json"] + list(flags) + [path],
                capture_output=True, text=True)
        return proc

    def codes(self, content):
        proc = self.run_script(content)
        self.assertEqual(0, proc.returncode, proc.stderr)
        data = json.loads(proc.stdout)
        return [f["code"] for f in data["findings"]]

    def test_fixed_height_text(self):
        body = ('<TextView android:id="@+id/t" android:layout_width="match_parent" '
                'android:layout_height="48dp" android:textSize="16sp" android:text="x"/>')
        self.assertIn("fixed-height-text", self.codes(layout(body)))

    def test_fixed_height_divider_not_reported(self):
        body = ('<TextView android:layout_width="match_parent" '
                'android:layout_height="1dp" android:text="" />')
        self.assertNotIn("fixed-height-text", self.codes(layout(body)))

    def test_wrap_content_ok(self):
        body = ('<TextView android:layout_width="match_parent" '
                'android:layout_height="wrap_content" android:textSize="16sp" android:text="x"/>')
        self.assertNotIn("fixed-height-text", self.codes(layout(body)))

    def test_non_sp_text_size(self):
        body = ('<TextView android:layout_width="wrap_content" '
                'android:layout_height="wrap_content" android:textSize="16px" android:text="x"/>')
        self.assertIn("non-sp-text-size", self.codes(layout(body)))

    def test_nested_vertical_scroll(self):
        content = ('<?xml version="1.0" encoding="utf-8"?><ScrollView %s '
                   'android:layout_width="match_parent" android:layout_height="match_parent">'
                   '<androidx.recyclerview.widget.RecyclerView android:layout_width="match_parent" '
                   'android:layout_height="wrap_content"/></ScrollView>' % NS)
        self.assertIn("nested-scroll", self.codes(content))

    def test_horizontal_scroll_not_reported(self):
        content = ('<?xml version="1.0" encoding="utf-8"?><HorizontalScrollView %s '
                   'android:layout_width="match_parent" android:layout_height="wrap_content">'
                   '<androidx.recyclerview.widget.RecyclerView android:layout_width="wrap_content" '
                   'android:layout_height="wrap_content"/></HorizontalScrollView>' % NS)
        self.assertNotIn("nested-scroll", self.codes(content))

    def test_nested_weight(self):
        body = ('<LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content" '
                'android:orientation="horizontal">'
                '<LinearLayout android:layout_width="0dp" android:layout_height="wrap_content" '
                'android:layout_weight="1" android:orientation="vertical">'
                '<LinearLayout android:layout_width="match_parent" android:layout_height="wrap_content" '
                'android:layout_weight="1" android:orientation="vertical">'
                '<TextView android:layout_width="0dp" android:layout_height="wrap_content" '
                'android:layout_weight="1" android:text="x"/></LinearLayout>'
                '</LinearLayout></LinearLayout>')
        self.assertIn("nested-weight", self.codes(layout(body)))

    def test_scroll_match_height(self):
        content = ('<?xml version="1.0" encoding="utf-8"?><ScrollView %s '
                   'android:layout_width="match_parent" android:layout_height="match_parent">'
                   '<LinearLayout android:layout_width="match_parent" '
                   'android:layout_height="match_parent"/></ScrollView>' % NS)
        self.assertIn("scroll-match-height", self.codes(content))

    def test_strict_exit_code(self):
        body = ('<TextView android:layout_width="match_parent" '
                'android:layout_height="48dp" android:text="x"/>')
        self.assertEqual(1, self.run_script(layout(body), "--strict").returncode)
        self.assertEqual(0, self.run_script(layout(body)).returncode)

    def test_parse_error_is_reported_not_crash(self):
        self.assertIn("parse-error", self.codes("<LinearLayout>"))


if __name__ == "__main__":
    unittest.main()
