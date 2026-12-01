from scheduler import Scheduler


class SJFScheduler(Scheduler):
    """Shortest Job First (SJF - Non-Preemptive) Zamanlayıcı (Simulator Uyumlu)."""

    name = "SJF"

    def select_next(self, current_time):
        """Kuyruktan çalışma süresi (burst_time) en kısa olan süreci seçer."""
        if self.ready_queue.is_empty():
            return None
        # En kısa burst_time'a sahip olanı seçiyoruz.
        # Eşitlik durumunda geliş zamanına (arrival_time) ve id'ye bakarak kararlı seçim yapıyoruz.
        return self.ready_queue.pop_min(
            key=lambda p: (p.burst_time, p.arrival_time, len(p.process_id), p.process_id)
        )