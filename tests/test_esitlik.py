"""Eşitlik durumunda (P2 vs P10) seçim sırası testi.

Metin sıralamasında "P10" < "P2" olduğu için process_id ile eşitlik bozulduğunda
P10 hatalı şekilde P2'den önce seçiliyordu. Dosya/kuyruk sırasına göre P2'nin
SJF, SRTF ve Priority algoritmalarında P10'dan önce seçildiğini doğrular.
"""

import os
import sys
import unittest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from algorithms.priority import PriorityScheduler
from algorithms.sjf import SJFScheduler
from algorithms.srtf import SRTFScheduler
from process import Process
from simulator import Simulator


class TestEsitlikSirasi(unittest.TestCase):
    """P2 ve P10 eşit koşullarda birlikteyken P2'nin önce seçildiğini doğrular."""

    def setUp(self):
        # P2 dosyada/listede P10'dan önce gelir; tüm değerleri eşittir.
        self.processes = [
            Process("P2", arrival_time=0, burst_time=3, priority=2),
            Process("P10", arrival_time=0, burst_time=3, priority=2),
        ]
        self.simulator = Simulator(self.processes)

    def test_sjf_p2_once_secilir(self):
        result = self.simulator.run(SJFScheduler())
        sira = [e.process_id for e in result.gantt_chart.entries]
        self.assertEqual(sira, ["P2", "P10"])

    def test_srtf_p2_once_secilir(self):
        result = self.simulator.run(SRTFScheduler())
        sira = [e.process_id for e in result.gantt_chart.entries]
        self.assertEqual(sira, ["P2", "P10"])

    def test_priority_p2_once_secilir(self):
        for preemptive in (False, True):
            with self.subTest(preemptive=preemptive):
                result = self.simulator.run(PriorityScheduler(preemptive=preemptive))
                sira = [e.process_id for e in result.gantt_chart.entries]
                self.assertEqual(sira, ["P2", "P10"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
