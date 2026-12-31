"""
扩展 20 道工程级 Python Bug 修复基准题（与原 10 题合并为 30 题 Benchmark）
覆盖：字符串/协议解析、状态机/并发逻辑、数据结构、工程工具、数值与安全边界
"""

EXTRA_TASKS = {
    "11_semver": {
        "id": "11_semver",
        "title": "11. 语义化版本号比较（字典序误判修复）",
        "prompt": "修复 semver.py 中的 compare_versions 函数，按整数语义比较主/次/修订号（返回 -1/0/1），通过 test_solution.py。",
        "files": {
            "semver.py": (
                "def compare_versions(v1: str, v2: str) -> int:\n"
                "    if v1 < v2:\n"
                "        return -1\n"
                "    if v1 > v2:\n"
                "        return 1\n"
                "    return 0\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom semver import compare_versions\n\n"
                "class TestSemver(unittest.TestCase):\n"
                "    def test_numeric_order(self):\n"
                "        self.assertEqual(compare_versions('1.10.0', '1.2.0'), 1)\n"
                "        self.assertEqual(compare_versions('1.2', '1.2.0'), 0)\n"
                "        self.assertEqual(compare_versions('2.0.1', '2.1.0'), -1)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "12_rle_codec": {
        "id": "12_rle_codec",
        "title": "12. 游程编码（RLE）多位数解码 Bug",
        "prompt": "修复 rle.py 中的 decode_rle 函数，正确支持超过 9 次重复的多位数计数（如 a12b2），通过 test_solution.py。",
        "files": {
            "rle.py": (
                "def decode_rle(s: str) -> str:\n"
                "    out = []\n"
                "    for i in range(0, len(s), 2):\n"
                "        out.append(s[i] * int(s[i + 1]))\n"
                "    return ''.join(out)\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom rle import decode_rle\n\n"
                "class TestRLE(unittest.TestCase):\n"
                "    def test_multidigit(self):\n"
                "        self.assertEqual(decode_rle('a12b2'), 'a' * 12 + 'bb')\n"
                "        self.assertEqual(decode_rle(''), '')\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "13_url_query": {
        "id": "13_url_query",
        "title": "13. URL Query 解析重复键与空值 Bug",
        "prompt": "修复 query_parser.py 中的 parse_query 函数，正确处理空字符串、含 '=' 的值和重复键（转为列表），通过 test_solution.py。",
        "files": {
            "query_parser.py": (
                "def parse_query(qs: str) -> dict:\n"
                "    res = {}\n"
                "    for pair in qs.split('&'):\n"
                "        k, v = pair.split('=')\n"
                "        res[k] = v\n"
                "    return res\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom query_parser import parse_query\n\n"
                "class TestQuery(unittest.TestCase):\n"
                "    def test_cases(self):\n"
                "        self.assertEqual(parse_query(''), {})\n"
                "        self.assertEqual(parse_query('a=1&b=x=y'), {'a': '1', 'b': 'x=y'})\n"
                "        self.assertEqual(parse_query('tag=ai&tag=ml'), {'tag': ['ai', 'ml']})\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "14_bracket_match": {
        "id": "14_bracket_match",
        "title": "14. 多类型括号匹配栈空异常修复",
        "prompt": "修复 brackets.py 中的 is_balanced 函数，支持 ()[]{} 嵌套匹配并避免右括号开头抛 IndexError，通过 test_solution.py。",
        "files": {
            "brackets.py": (
                "def is_balanced(s: str) -> bool:\n"
                "    pairs = {')': '(', ']': '[', '}': '{'}\n"
                "    stack = []\n"
                "    for ch in s:\n"
                "        if ch in '([{':\n"
                "            stack.append(ch)\n"
                "        elif ch in pairs:\n"
                "            if stack.pop() != pairs[ch]:\n"
                "                return False\n"
                "    return True\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom brackets import is_balanced\n\n"
                "class TestBrackets(unittest.TestCase):\n"
                "    def test_balanced(self):\n"
                "        self.assertTrue(is_balanced('([{}])'))\n"
                "        self.assertFalse(is_balanced(']('))\n"
                "        self.assertFalse(is_balanced('(('))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "15_top_k_words": {
        "id": "15_top_k_words",
        "title": "15. 词频 Top-K 大小写与同频字典序排序 Bug",
        "prompt": "修复 word_freq.py 中的 top_k_words 函数，忽略大小写统计词频，按频次降序、同频按字母升序返回前 k 个词，通过 test_solution.py。",
        "files": {
            "word_freq.py": (
                "from collections import Counter\n\n"
                "def top_k_words(words: list[str], k: int) -> list[str]:\n"
                "    cnt = Counter(words)\n"
                "    return [w for w, _ in cnt.most_common(k)]\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom word_freq import top_k_words\n\n"
                "class TestTopK(unittest.TestCase):\n"
                "    def test_tie_and_case(self):\n"
                "        self.assertEqual(top_k_words(['Beta', 'alpha', 'ALPHA', 'beta', 'gamma'], 2), ['alpha', 'beta'])\n"
                "        self.assertEqual(top_k_words(['b', 'a', 'c'], 2), ['a', 'b'])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "16_sliding_max": {
        "id": "16_sliding_max",
        "title": "16. 滑动窗口最大值边界与空输入修复",
        "prompt": "修复 sliding_max.py 中的 max_sliding_window 函数，正确处理 k=1、k==len(nums) 与空列表，通过 test_solution.py。",
        "files": {
            "sliding_max.py": (
                "def max_sliding_window(nums: list[int], k: int) -> list[int]:\n"
                "    return [max(nums[i:i+k]) for i in range(len(nums) - k)]\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom sliding_max import max_sliding_window\n\n"
                "class TestSlidingMax(unittest.TestCase):\n"
                "    def test_windows(self):\n"
                "        self.assertEqual(max_sliding_window([1, 3, -1, -3, 5], 3), [3, 3, 5])\n"
                "        self.assertEqual(max_sliding_window([4, 2], 2), [4])\n"
                "        self.assertEqual(max_sliding_window([], 3), [])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "17_matrix_transpose": {
        "id": "17_matrix_transpose",
        "title": "17. 非方阵转置越界与空矩阵处理",
        "prompt": "修复 matrix_ops.py 中的 transpose 函数，支持任意 m x n 矩形矩阵和空矩阵，通过 test_solution.py。",
        "files": {
            "matrix_ops.py": (
                "def transpose(mat: list[list[int]]) -> list[list[int]]:\n"
                "    n = len(mat)\n"
                "    return [[mat[r][c] for r in range(n)] for c in range(n)]\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom matrix_ops import transpose\n\n"
                "class TestMatrix(unittest.TestCase):\n"
                "    def test_rect(self):\n"
                "        self.assertEqual(transpose([[1, 2, 3], [4, 5, 6]]), [[1, 4], [2, 5], [3, 6]])\n"
                "        self.assertEqual(transpose([]), [])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "18_ttl_cache": {
        "id": "18_ttl_cache",
        "title": "18. TTL 过期缓存边界条件 Bug",
        "prompt": "修复 ttl_cache.py 中的 TTLCache，确保在 now >= expire_at 时视为过期返回 None，通过 test_solution.py。",
        "files": {
            "ttl_cache.py": (
                "class TTLCache:\n"
                "    def __init__(self):\n"
                "        self.store = {}\n\n"
                "    def set(self, key: str, value, ttl: float, now: float):\n"
                "        self.store[key] = (value, now + ttl)\n\n"
                "    def get(self, key: str, now: float):\n"
                "        if key not in self.store:\n"
                "            return None\n"
                "        val, exp = self.store[key]\n"
                "        if now > exp + 1:\n"
                "            return None\n"
                "        return val\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom ttl_cache import TTLCache\n\n"
                "class TestTTL(unittest.TestCase):\n"
                "    def test_expiry(self):\n"
                "        c = TTLCache()\n"
                "        c.set('k', 42, ttl=5.0, now=10.0)\n"
                "        self.assertEqual(c.get('k', now=14.9), 42)\n"
                "        self.assertIsNone(c.get('k', now=15.0))\n"
                "        self.assertIsNone(c.get('k', now=15.5))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "19_circuit_breaker": {
        "id": "19_circuit_breaker",
        "title": "19. 熔断器状态机（CLOSED/OPEN/HALF_OPEN）切换 Bug",
        "prompt": "修复 breaker.py 中的 CircuitBreaker，连续失败达到 threshold 进入 OPEN，冷却 recovery_time 后进入 HALF_OPEN，成功后恢复 CLOSED，通过 test_solution.py。",
        "files": {
            "breaker.py": (
                "class CircuitBreaker:\n"
                "    def __init__(self, threshold: int = 3, recovery_time: float = 10.0):\n"
                "        self.threshold = threshold\n"
                "        self.recovery_time = recovery_time\n"
                "        self.failures = 0\n"
                "        self.state = 'CLOSED'\n"
                "        self.opened_at = 0.0\n\n"
                "    def allow_request(self, now: float) -> bool:\n"
                "        if self.state == 'OPEN':\n"
                "            return False\n"
                "        return True\n\n"
                "    def record_failure(self, now: float):\n"
                "        self.failures += 1\n"
                "        if self.failures > self.threshold:\n"
                "            self.state = 'OPEN'\n"
                "            self.opened_at = now\n\n"
                "    def record_success(self):\n"
                "        self.failures = 0\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom breaker import CircuitBreaker\n\n"
                "class TestBreaker(unittest.TestCase):\n"
                "    def test_lifecycle(self):\n"
                "        cb = CircuitBreaker(threshold=2, recovery_time=5.0)\n"
                "        cb.record_failure(1.0)\n"
                "        cb.record_failure(2.0)\n"
                "        self.assertEqual(cb.state, 'OPEN')\n"
                "        self.assertFalse(cb.allow_request(5.0))\n"
                "        self.assertTrue(cb.allow_request(7.0))\n"
                "        self.assertEqual(cb.state, 'HALF_OPEN')\n"
                "        cb.record_success()\n"
                "        self.assertEqual(cb.state, 'CLOSED')\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "20_path_sanitizer": {
        "id": "20_path_sanitizer",
        "title": "20. 沙箱路径穿越安全校验 Bug（前缀绕过漏洞）",
        "prompt": "修复 safe_path.py 中的 is_within_root 函数，防止 '/tmp/sandbox_evil' 绕过 '/tmp/sandbox' 前缀校验及 '..' 穿越，通过 test_solution.py。",
        "files": {
            "safe_path.py": (
                "import os\n\n"
                "def is_within_root(root: str, target: str) -> bool:\n"
                "    return os.path.abspath(target).startswith(os.path.abspath(root))\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom safe_path import is_within_root\n\n"
                "class TestSafePath(unittest.TestCase):\n"
                "    def test_prefix_bypass(self):\n"
                "        self.assertTrue(is_within_root('/tmp/sandbox', '/tmp/sandbox/a.py'))\n"
                "        self.assertFalse(is_within_root('/tmp/sandbox', '/tmp/sandbox_evil/a.py'))\n"
                "        self.assertFalse(is_within_root('/tmp/sandbox', '/tmp/sandbox/../etc/passwd'))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "21_chunk_text": {
        "id": "21_chunk_text",
        "title": "21. RAG 文本重叠分块死循环与末尾遗漏 Bug",
        "prompt": "修复 chunker.py 中的 chunk_text 函数，按 size 和 overlap 切分文本，避免 overlap >= size 死循环且不丢失末尾文本，通过 test_solution.py。",
        "files": {
            "chunker.py": (
                "def chunk_text(text: str, size: int, overlap: int = 0) -> list[str]:\n"
                "    chunks = []\n"
                "    i = 0\n"
                "    while i + size < len(text):\n"
                "        chunks.append(text[i:i+size])\n"
                "        i += size - overlap\n"
                "    return chunks\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom chunker import chunk_text\n\n"
                "class TestChunker(unittest.TestCase):\n"
                "    def test_overlap_and_tail(self):\n"
                "        self.assertEqual(chunk_text('abcdefg', size=4, overlap=2), ['abcd', 'cdef', 'efg'])\n"
                "        self.assertEqual(chunk_text('hi', size=5, overlap=0), ['hi'])\n"
                "        with self.assertRaises(ValueError):\n"
                "            chunk_text('abcd', size=3, overlap=3)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "22_json_extract": {
        "id": "22_json_extract",
        "title": "22. 从大模型输出中提取首段合法 JSON（多花括号干扰）",
        "prompt": "修复 json_extract.py 中的 extract_first_json 函数，正确解析包含嵌套对象及尾部额外文本的响应，通过 test_solution.py。",
        "files": {
            "json_extract.py": (
                "import json\n\n"
                "def extract_first_json(text: str) -> dict:\n"
                "    s = text.find('{')\n"
                "    e = text.rfind('}')\n"
                "    return json.loads(text[s:e+1])\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom json_extract import extract_first_json\n\n"
                "class TestJsonExtract(unittest.TestCase):\n"
                "    def test_trailing_brace_text(self):\n"
                "        raw = '思考完毕：{\"tool\": \"run\", \"args\": {\"a\": 1}} 备注：{非JSON}'\n"
                "        self.assertEqual(extract_first_json(raw), {'tool': 'run', 'args': {'a': 1}})\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "23_percentile_p95": {
        "id": "23_percentile_p95",
        "title": "23. P95 延迟百分位数计算未排序与越界 Bug",
        "prompt": "修复 metrics.py 中的 percentile 函数（使用最近秩或线性插值标准），正确处理乱序输入、单元素及空列表抛 ValueError，通过 test_solution.py。",
        "files": {
            "metrics.py": (
                "def percentile(values: list[float], p: float) -> float:\n"
                "    idx = int(len(values) * p / 100)\n"
                "    return values[idx]\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom metrics import percentile\n\n"
                "class TestMetrics(unittest.TestCase):\n"
                "    def test_p95_and_bounds(self):\n"
                "        vals = [10, 1, 5, 2, 8, 3, 9, 4, 7, 6]\n"
                "        self.assertGreaterEqual(percentile(vals, 95), 9)\n"
                "        self.assertEqual(percentile([42.0], 100), 42.0)\n"
                "        with self.assertRaises(ValueError):\n"
                "            percentile([], 95)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "24_topo_sort": {
        "id": "24_topo_sort",
        "title": "24. 任务依赖 DAG 拓扑排序环检测与遗漏节点 Bug",
        "prompt": "修复 dag_sort.py 中的 topo_sort 函数，返回满足所有依赖顺序的节点列表，若存在环则抛 ValueError，通过 test_solution.py。",
        "files": {
            "dag_sort.py": (
                "def topo_sort(deps: dict[str, list[str]]) -> list[str]:\n"
                "    # deps[node] = list of prerequisites that must run before node\n"
                "    return list(deps.keys())\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom dag_sort import topo_sort\n\n"
                "class TestTopo(unittest.TestCase):\n"
                "    def test_order(self):\n"
                "        order = topo_sort({'deploy': ['build'], 'build': ['test'], 'test': []})\n"
                "        self.assertEqual(order, ['test', 'build', 'deploy'])\n"
                "    def test_cycle_raises(self):\n"
                "        with self.assertRaises(ValueError):\n"
                "            topo_sort({'a': ['b'], 'b': ['a']})\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "25_env_expand": {
        "id": "25_env_expand",
        "title": "25. 模板变量替换默认值与未定义键处理 Bug",
        "prompt": "修复 template.py 中的 render_vars 函数，支持 ${KEY} 和 ${KEY:-default} 语法，通过 test_solution.py。",
        "files": {
            "template.py": (
                "def render_vars(tpl: str, env: dict[str, str]) -> str:\n"
                "    for k, v in env.items():\n"
                "        tpl = tpl.replace('${' + k + '}', v)\n"
                "    return tpl\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom template import render_vars\n\n"
                "class TestTemplate(unittest.TestCase):\n"
                "    def test_defaults(self):\n"
                "        self.assertEqual(render_vars('http://${HOST:-localhost}:${PORT:-8000}', {'PORT': '9000'}), 'http://localhost:9000')\n"
                "        self.assertEqual(render_vars('${A}-${B:-x}', {'A': '1'}), '1-x')\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "26_dedup_order": {
        "id": "26_dedup_order",
        "title": "26. 列表按 key 去重并保持首次出现顺序 Bug",
        "prompt": "修复 dedup.py 中的 dedup_by_key 函数，按指定字典键去重并严格保留首次出现顺序，通过 test_solution.py。",
        "files": {
            "dedup.py": (
                "def dedup_by_key(items: list[dict], key: str) -> list[dict]:\n"
                "    mapping = {item[key]: item for item in items}\n"
                "    return list(mapping.values())\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom dedup import dedup_by_key\n\n"
                "class TestDedup(unittest.TestCase):\n"
                "    def test_keep_first(self):\n"
                "        rows = [{'id': 1, 'v': 'first'}, {'id': 2, 'v': 'x'}, {'id': 1, 'v': 'second'}]\n"
                "        self.assertEqual(dedup_by_key(rows, 'id'), [{'id': 1, 'v': 'first'}, {'id': 2, 'v': 'x'}])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "27_diff_stats": {
        "id": "27_diff_stats",
        "title": "27. Unified Diff 增删行数统计误计文件头 Bug",
        "prompt": "修复 diff_counter.py 中的 count_diff_lines 函数，统计 unified diff 中真实新增(+)和删除(-)行数，排除 +++ / --- 文件头，通过 test_solution.py。",
        "files": {
            "diff_counter.py": (
                "def count_diff_lines(diff_text: str) -> tuple[int, int]:\n"
                "    added = sum(1 for l in diff_text.splitlines() if l.startswith('+'))\n"
                "    removed = sum(1 for l in diff_text.splitlines() if l.startswith('-'))\n"
                "    return added, removed\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom diff_counter import count_diff_lines\n\n"
                "class TestDiffStats(unittest.TestCase):\n"
                "    def test_ignore_headers(self):\n"
                "        diff = '--- a/app.py\\n+++ b/app.py\\n@@ -1,2 +1,2 @@\\n-old\\n+new1\\n+new2\\n context'\n"
                "        self.assertEqual(count_diff_lines(diff), (2, 1))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "28_weighted_choice": {
        "id": "28_weighted_choice",
        "title": "28. 温度缩放 Softmax 数值上溢（OverflowError）修复",
        "prompt": "修复 softmax.py 中的 softmax 函数，使用减去最大值的数值稳定写法避免大输入溢出，通过 test_solution.py。",
        "files": {
            "softmax.py": (
                "import math\n\n"
                "def softmax(logits: list[float]) -> list[float]:\n"
                "    exps = [math.exp(x) for x in logits]\n"
                "    s = sum(exps)\n"
                "    return [e / s for e in exps]\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom softmax import softmax\n\n"
                "class TestSoftmax(unittest.TestCase):\n"
                "    def test_large_logits(self):\n"
                "        probs = softmax([1000.0, 1000.0])\n"
                "        self.assertAlmostEqual(probs[0], 0.5)\n"
                "        self.assertAlmostEqual(sum(probs), 1.0)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "29_pid_clamp": {
        "id": "29_pid_clamp",
        "title": "29. PID 控制器抗积分饱和（Anti-windup）与输出限幅 Bug",
        "prompt": "修复 pid.py 中的 PIDController.step 函数，加入积分项限幅与最终输出 [-out_limit, out_limit] 限幅，通过 test_solution.py。",
        "files": {
            "pid.py": (
                "class PIDController:\n"
                "    def __init__(self, kp: float, ki: float, kd: float, out_limit: float = 10.0, i_limit: float = 5.0):\n"
                "        self.kp, self.ki, self.kd = kp, ki, kd\n"
                "        self.out_limit, self.i_limit = out_limit, i_limit\n"
                "        self.integral = 0.0\n"
                "        self.prev_err = 0.0\n\n"
                "    def step(self, err: float, dt: float) -> float:\n"
                "        self.integral += err * dt\n"
                "        deriv = (err - self.prev_err) / dt\n"
                "        self.prev_err = err\n"
                "        return self.kp * err + self.ki * self.integral + self.kd * deriv\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom pid import PIDController\n\n"
                "class TestPID(unittest.TestCase):\n"
                "    def test_clamping(self):\n"
                "        p = PIDController(kp=2.0, ki=1.0, kd=0.0, out_limit=10.0, i_limit=3.0)\n"
                "        out = p.step(100.0, dt=1.0)\n"
                "        self.assertEqual(out, 10.0)\n"
                "        self.assertLessEqual(p.integral, 3.0)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "30_log_truncate": {
        "id": "30_log_truncate",
        "title": "30. 上下文头尾保留截断工具（Head+Tail Truncation）Bug",
        "prompt": "修复 truncate.py 中的 head_tail_truncate 函数，当文本长度超过 max_chars 时保留头尾信息且总长度不超过 max_chars，通过 test_solution.py。",
        "files": {
            "truncate.py": (
                "def head_tail_truncate(text: str, max_chars: int) -> str:\n"
                "    if len(text) <= max_chars:\n"
                "        return text\n"
                "    half = max_chars // 2\n"
                "    return text[:half] + '\\n...[TRUNCATED]...\\n' + text[-half:]\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom truncate import head_tail_truncate\n\n"
                "class TestTruncate(unittest.TestCase):\n"
                "    def test_exact_budget(self):\n"
                "        s = 'A' * 100 + 'B' * 100\n"
                "        out = head_tail_truncate(s, 50)\n"
                "        self.assertLessEqual(len(out), 50)\n"
                "        self.assertTrue(out.startswith('A'))\n"
                "        self.assertTrue(out.endswith('B'))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
}
