from scheduler import Scheduler


class FCFSScheduler(Scheduler):
    """First-Come, First-Served (FCFS) Zamanlayıcı (Simulator Uyumlu)."""

    name = "FCFS"

    def select_next(self, current_time):
        """Kuyruktan sıradaki ilk süreci seçer (Geliş sırasına göre)."""
        if self.ready_queue.is_empty():
            return None
        return self.ready_queue.pop_first()