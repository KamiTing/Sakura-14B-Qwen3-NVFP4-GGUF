import io
import unittest

from sakura_tw import bundle
from sakura_tw.convert import Converter
from sakura_tw.runtime import dispatch


class ConversionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bundle.external()
        cls.cc = Converter(cls.data)

    def test_bundle(self):
        record = bundle.encode(self.data)
        self.assertEqual(len(record) % 32, 0)
        data = bundle.read_bundle(io.BytesIO(bundle.EXTENDED + record))
        self.assertEqual(data, self.data)
        self.assertEqual(set(data), {"profile", "source", "tables", "license", "notice"})
        self.assertEqual([len(data["tables"][k].splitlines()) for k in bundle.TABLES],
                         [49051, 3980, 39])
        with self.assertRaises(ValueError):
            bundle.read_bundle(io.BytesIO(bundle.EXTENDED + record[:-100]))

    def test_standard(self):
        self.assertEqual(self.cc.convert("出租车位。女佣人打开窗户。"), "出租車位。女傭人打開窗戶。")
        self.assertEqual(self.cc.convert("她的头发"), "她的頭髮")

    def test_protect(self):
        c = Converter(self.data, {"维里安": "維里安", "维": "維"})
        self.assertEqual(c.convert('<b title="发">维里安</b>\r\n維里安[[发:3]]'),
                         '<b title="发">維里安</b>\r\n維里安[[发:3]]')

    def test_breeze(self):
        c = Converter(self.data, {"维里安": "維里安"}, lambda s: s.replace("书", "書"))
        self.assertEqual(c.convert(" 维里安3本书\n\n[[id:3]]书 "), " 維里安3本書\n\n[[id:3]]書 ")
        with self.assertRaises(ValueError):
            c.convert("〔T1〕")

    def test_breeze_repair(self):
        c = Converter(self.data, breeze=lambda s: "書" if s == "书" else "39")
        self.assertEqual(c.convert("「书」2"), "「書」2")
        with self.assertRaises(ValueError):
            c.convert("数字2")

    def test_api(self):
        class Backend:
            def call(self, path, data):
                return {"content": "开窗", "tokens_predicted": 2}
        result = dispatch(Backend(), self.cc.convert, "/completion", {})
        self.assertEqual(result, {"content": "開窗", "tokens_predicted": 2})
        with self.assertRaises(ValueError):
            dispatch(Backend(), self.cc.convert, "/completion", {"stream": True})


if __name__ == "__main__":
    unittest.main()
