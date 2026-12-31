"""
10 道真实 Python 代码修复自动评测基准集（对标 Inspect AI / SWE-bench）
===================================================================
每道题包含：
- id / title / prompt：任务描述
- files：初始化到独立沙箱的有 Bug 源码 + 独立单元测试 test_solution.py
- demo_steps（可选）：用于离线可视化单步演示
"""

TASKS = {
    "01_pricing": {
        "id": "01_pricing",
        "title": "01. 折扣方向与除零异常修复",
        "prompt": "沙箱中的 pricing.py 存在逻辑 Bug，导致 test_solution.py 失败。请定位并修复 pricing.py，直到所有测试通过。",
        "files": {
            "pricing.py": (
                "def apply_discount(price: float, discount_pct: float) -> float:\n"
                "    return price * (1 + discount_pct / 100.0)\n\n"
                "def unit_price(total: float, qty: int) -> float:\n"
                "    return total / qty\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom pricing import apply_discount, unit_price\n\n"
                "class TestPricing(unittest.TestCase):\n"
                "    def test_discount(self):\n"
                "        self.assertAlmostEqual(apply_discount(100, 20), 80.0)\n"
                "        self.assertAlmostEqual(apply_discount(50, 0), 50.0)\n"
                "    def test_unit_price(self):\n"
                "        self.assertEqual(unit_price(100, 4), 25.0)\n"
                "        with self.assertRaises(ValueError):\n"
                "            unit_price(100, 0)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
        "demo_steps": [
            {"thought": "先运行单测查看报错。", "tool": "run_tests", "args": {"cmd": "test_solution.py"}},
            {"thought": "读取 pricing.py 定位 Bug。", "tool": "read_file", "args": {"path": "pricing.py"}},
            {
                "thought": "修复折扣方向并补齐 qty<=0 的 ValueError。",
                "tool": "edit_file",
                "args": {
                    "path": "pricing.py",
                    "old_str": "def apply_discount(price: float, discount_pct: float) -> float:\n    return price * (1 + discount_pct / 100.0)\n\ndef unit_price(total: float, qty: int) -> float:\n    return total / qty",
                    "new_str": "def apply_discount(price: float, discount_pct: float) -> float:\n    return price * (1.0 - discount_pct / 100.0)\n\ndef unit_price(total: float, qty: int) -> float:\n    if qty <= 0:\n        raise ValueError('qty must be positive')\n    return total / qty",
                },
            },
            {"thought": "重跑测试验证修复。", "tool": "run_tests", "args": {"cmd": "test_solution.py"}},
            {"thought": "测试通过，结束任务。", "tool": "finish", "args": {"summary": "修复折扣方向与除零问题。"}},
        ],
    },
    "02_moving_avg": {
        "id": "02_moving_avg",
        "title": "02. 滑动窗口均值边界与参数校验",
        "prompt": "修复 moving_avg.py 中的滑动窗口均值函数，使其通过 test_solution.py。",
        "files": {
            "moving_avg.py": (
                "def moving_average(nums: list[float], window: int) -> list[float]:\n"
                "    res = []\n"
                "    for i in range(len(nums) - window):\n"
                "        res.append(sum(nums[i:i+window]) / window)\n"
                "    return res\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom moving_avg import moving_average\n\n"
                "class TestMovingAvg(unittest.TestCase):\n"
                "    def test_basic(self):\n"
                "        self.assertEqual(moving_average([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])\n"
                "    def test_window_gt_len(self):\n"
                "        self.assertEqual(moving_average([1, 2], 5), [])\n"
                "    def test_invalid_window(self):\n"
                "        with self.assertRaises(ValueError):\n"
                "            moving_average([1, 2, 3], 0)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "03_binary_search": {
        "id": "03_binary_search",
        "title": "03. 二分查找左边界 off-by-one 修复",
        "prompt": "修复 bsearch.py 中的 lower_bound 函数，使其返回有序数组中第一个 >= target 的索引（若不存在返回 len(arr)），并通过 test_solution.py。",
        "files": {
            "bsearch.py": (
                "def lower_bound(arr: list[int], target: int) -> int:\n"
                "    lo, hi = 0, len(arr) - 1\n"
                "    while lo < hi:\n"
                "        mid = (lo + hi) // 2\n"
                "        if arr[mid] <= target:\n"
                "            lo = mid + 1\n"
                "        else:\n"
                "            hi = mid\n"
                "    return lo\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom bsearch import lower_bound\n\n"
                "class TestBSearch(unittest.TestCase):\n"
                "    def test_duplicates(self):\n"
                "        self.assertEqual(lower_bound([1, 2, 2, 2, 5], 2), 1)\n"
                "    def test_greater_than_all(self):\n"
                "        self.assertEqual(lower_bound([1, 3, 5], 10), 3)\n"
                "    def test_empty(self):\n"
                "        self.assertEqual(lower_bound([], 5), 0)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "04_intervals": {
        "id": "04_intervals",
        "title": "04. 区间合并未排序与端点重叠 Bug",
        "prompt": "修复 intervals.py 中的 merge_intervals 函数，正确合并乱序及端点相接的闭区间，通过 test_solution.py。",
        "files": {
            "intervals.py": (
                "def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:\n"
                "    if not intervals:\n"
                "        return []\n"
                "    merged = [intervals[0]]\n"
                "    for start, end in intervals[1:]:\n"
                "        if start < merged[-1][1]:\n"
                "            merged[-1][1] = end\n"
                "        else:\n"
                "            merged.append([start, end])\n"
                "    return merged\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom intervals import merge_intervals\n\n"
                "class TestIntervals(unittest.TestCase):\n"
                "    def test_unsorted_and_touching(self):\n"
                "        self.assertEqual(merge_intervals([[4, 5], [1, 4]]), [[1, 5]])\n"
                "    def test_nested(self):\n"
                "        self.assertEqual(merge_intervals([[1, 10], [2, 5]]), [[1, 10]])\n"
                "    def test_empty(self):\n"
                "        self.assertEqual(merge_intervals([]), [])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "05_lru_cache": {
        "id": "05_lru_cache",
        "title": "05. LRU 缓存淘汰顺序与更新 Bug",
        "prompt": "修复 cache.py 中的 LRUCache 实现，使其正确刷新访问顺序并淘汰最久未使用的键，通过 test_solution.py。",
        "files": {
            "cache.py": (
                "from collections import OrderedDict\n\n"
                "class LRUCache:\n"
                "    def __init__(self, capacity: int):\n"
                "        self.capacity = capacity\n"
                "        self.data = OrderedDict()\n\n"
                "    def get(self, key: str):\n"
                "        if key not in self.data:\n"
                "            return None\n"
                "        return self.data[key]\n\n"
                "    def put(self, key: str, value):\n"
                "        self.data[key] = value\n"
                "        if len(self.data) > self.capacity:\n"
                "            self.data.popitem(last=True)\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom cache import LRUCache\n\n"
                "class TestLRU(unittest.TestCase):\n"
                "    def test_eviction_after_get(self):\n"
                "        c = LRUCache(2)\n"
                "        c.put('a', 1)\n"
                "        c.put('b', 2)\n"
                "        self.assertEqual(c.get('a'), 1)\n"
                "        c.put('c', 3)\n"
                "        self.assertIsNone(c.get('b'))\n"
                "        self.assertEqual(c.get('a'), 1)\n"
                "    def test_update_existing(self):\n"
                "        c = LRUCache(2)\n"
                "        c.put('a', 1)\n"
                "        c.put('b', 2)\n"
                "        c.put('a', 10)\n"
                "        c.put('c', 3)\n"
                "        self.assertEqual(c.get('a'), 10)\n"
                "        self.assertIsNone(c.get('b'))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "06_flatten_json": {
        "id": "06_flatten_json",
        "title": "06. 嵌套字典扁平化与空字典处理",
        "prompt": "修复 flatten.py 中的 flatten_dict 函数，用点号拼接嵌套键名并正确保留空字典叶子节点，通过 test_solution.py。",
        "files": {
            "flatten.py": (
                "def flatten_dict(d: dict, parent: str = '') -> dict:\n"
                "    items = {}\n"
                "    for k, v in d.items():\n"
                "        key = f'{parent}.{k}'\n"
                "        if isinstance(v, dict):\n"
                "            items.update(flatten_dict(v, key))\n"
                "        else:\n"
                "            items[key] = v\n"
                "    return items\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom flatten import flatten_dict\n\n"
                "class TestFlatten(unittest.TestCase):\n"
                "    def test_nested(self):\n"
                "        self.assertEqual(flatten_dict({'a': {'b': 1}, 'c': 2}), {'a.b': 1, 'c': 2})\n"
                "    def test_empty_subdict(self):\n"
                "        self.assertEqual(flatten_dict({'a': {}}), {'a': {}})\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "07_rate_limiter": {
        "id": "07_rate_limiter",
        "title": "07. 令牌桶限流器补充上限与扣减 Bug",
        "prompt": "修复 limiter.py 中的 TokenBucket 类，使其按时间补充令牌不超过 capacity，并在足够时扣减返回 True，通过 test_solution.py。",
        "files": {
            "limiter.py": (
                "class TokenBucket:\n"
                "    def __init__(self, capacity: float, rate: float, now: float = 0.0):\n"
                "        self.capacity = capacity\n"
                "        self.rate = rate\n"
                "        self.tokens = capacity\n"
                "        self.last = now\n\n"
                "    def allow(self, now: float, cost: float = 1.0) -> bool:\n"
                "        elapsed = now - self.last\n"
                "        self.tokens += elapsed * self.rate\n"
                "        if self.tokens >= cost:\n"
                "            self.tokens -= cost\n"
                "            return True\n"
                "        return False\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom limiter import TokenBucket\n\n"
                "class TestLimiter(unittest.TestCase):\n"
                "    def test_cap_and_refill(self):\n"
                "        b = TokenBucket(capacity=2, rate=1, now=0)\n"
                "        self.assertTrue(b.allow(10, 2))\n"
                "        self.assertFalse(b.allow(10, 1))\n"
                "        self.assertTrue(b.allow(11, 1))\n"
                "    def test_no_double_refill(self):\n"
                "        b = TokenBucket(capacity=5, rate=1, now=0)\n"
                "        self.assertTrue(b.allow(0, 5))\n"
                "        self.assertTrue(b.allow(2, 1))\n"
                "        self.assertTrue(b.allow(2, 1))\n"
                "        self.assertFalse(b.allow(2, 1))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "08_csv_summary": {
        "id": "08_csv_summary",
        "title": "08. CSV 缺失值与引号逗号解析 Bug",
        "prompt": "修复 csv_stats.py 中的 sum_column 函数，正确解析带引号逗号的 CSV 行并忽略空值，通过 test_solution.py。",
        "files": {
            "csv_stats.py": (
                "def sum_column(csv_text: str, col_name: str) -> float:\n"
                "    lines = csv_text.strip().splitlines()\n"
                "    header = lines[0].split(',')\n"
                "    idx = header.index(col_name)\n"
                "    total = 0.0\n"
                "    for line in lines[1:]:\n"
                "        parts = line.split(',')\n"
                "        total += float(parts[idx])\n"
                "    return total\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom csv_stats import sum_column\n\n"
                "class TestCSV(unittest.TestCase):\n"
                "    def test_quoted_and_missing(self):\n"
                "        data = 'name,score\\n\"Alice, Jr.\",10.5\\nBob,\\nCharlie,4.5'\n"
                "        self.assertAlmostEqual(sum_column(data, 'score'), 15.0)\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "09_retry_backoff": {
        "id": "09_retry_backoff",
        "title": "09. 指数退避重试装饰器次数与上限 Bug",
        "prompt": "修复 retry.py 中的 compute_delays 函数，生成共 retries 次指数退避延迟（base * 2**i）且不超过 max_delay，通过 test_solution.py。",
        "files": {
            "retry.py": (
                "def compute_delays(retries: int, base: float = 1.0, max_delay: float = 10.0) -> list[float]:\n"
                "    delays = []\n"
                "    for i in range(1, retries):\n"
                "        delays.append(base * (2 ** i))\n"
                "    return delays\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom retry import compute_delays\n\n"
                "class TestRetry(unittest.TestCase):\n"
                "    def test_exponential_cap(self):\n"
                "        self.assertEqual(compute_delays(5, base=1.0, max_delay=5.0), [1.0, 2.0, 4.0, 5.0, 5.0])\n"
                "    def test_zero(self):\n"
                "        self.assertEqual(compute_delays(0), [])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
    "10_dag_cycle": {
        "id": "10_dag_cycle",
        "title": "10. 有向图环检测（避免菱形误报）",
        "prompt": "修复 graph.py 中的 has_cycle 函数，正确区分有向环与普通菱形 DAG（无环），通过 test_solution.py。",
        "files": {
            "graph.py": (
                "def has_cycle(graph: dict[str, list[str]]) -> bool:\n"
                "    visited = set()\n"
                "    def dfs(node):\n"
                "        if node in visited:\n"
                "            return True\n"
                "        visited.add(node)\n"
                "        for nxt in graph.get(node, []):\n"
                "            if dfs(nxt):\n"
                "                return True\n"
                "        return False\n"
                "    return any(dfs(n) for n in graph)\n"
            ),
            "test_solution.py": (
                "import unittest\nfrom graph import has_cycle\n\n"
                "class TestGraph(unittest.TestCase):\n"
                "    def test_diamond_dag_no_cycle(self):\n"
                "        dag = {'A': ['B', 'C'], 'B': ['D'], 'C': ['D'], 'D': []}\n"
                "        self.assertFalse(has_cycle(dag))\n"
                "    def test_real_cycle(self):\n"
                "        cyc = {'A': ['B'], 'B': ['C'], 'C': ['A']}\n"
                "        self.assertTrue(has_cycle(cyc))\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        },
    },
}

from eval_suite_ext import EXTRA_TASKS

TASKS.update(EXTRA_TASKS)

