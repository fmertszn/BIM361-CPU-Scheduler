import sys
from analysis import run_all, best_algorithm, save_results_csv
from input_reader import read_processes, build_process, InputValidationError


def print_process_table(result):
    def show(value):
        return "-" if value is None else str(value)

    print(f"{'Süreç':<7}{'Geliş':>6}{'Süre':>6}{'Önc.':>6}"
          f"{'Başl.':>7}{'Bitiş':>7}{'Bekl.':>7}{'Dönüş':>7}")
    print("-" * 53)
    for p in result.processes:
        print(f"{p.process_id:<7}{p.arrival_time:>6}{p.burst_time:>6}{p.priority:>6}"
              f"{show(p.start_time):>7}{show(p.finish_time):>7}"
              f"{p.waiting_time:>7}{p.turnaround_time:>7}")


def print_comparison(results):
    print(f"{'Algoritma':<24}{'Ort.Bekl.':>10}{'Ort.Dönüş':>11}"
          f"{'Ort.Yanıt':>11}{'CPU %':>8}")
    print("-" * 64)
    for r in results:
        print(f"{r.algorithm_name:<24}{r.avg_waiting_time:>10.2f}"
              f"{r.avg_turnaround_time:>11.2f}{r.avg_response_time:>11.2f}"
              f"{r.cpu_utilization:>8.1f}")


def pop_option(name):
    """sys.argv'den '--name değer' çiftini çıkarıp değeri döner; yoksa None."""
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 >= len(sys.argv):
            print(f"Error: {name} için bir değer yazılmalı.")
            sys.exit(1)
        value = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return value
    return None

def read_processes_interactive():
    """Terminalden süreç girdisi alır, hatalı girişte tekrar sorar."""
    while True:
        try:
            n = int(input("Süreç sayısı: "))
            if n >= 1:
                break
        except ValueError:
            pass
        print("Geçerli bir sayı girin (en az 1).")

    processes = []
    for i in range(1, n + 1):
        pid = f"P{i}"
        while True:
            print(f"--- {pid} ---")
            arrival = input("Geliş zamanı: ")
            burst = input("Çalışma süresi: ")
            priority = input("Öncelik: ")
            try:
                p = build_process(pid, arrival, burst, priority)
                break
            except InputValidationError as e:
                for hata in e.errors:
                    print(f"  Hata: {hata}")
                print("Bu süreci tekrar girin.")
        processes.append(p)
    return processes


def main():
    graph = "--graph" in sys.argv
    if graph:
        sys.argv.remove("--graph")
    
    interactive = "--interactive" in sys.argv
    if interactive:
        sys.argv.remove("--interactive")

    random_count = pop_option("--random")
    seed = pop_option("--seed")

    filename = sys.argv[1] if len(sys.argv) > 1 else "processes.txt"
    try:
        time_quantum = int(sys.argv[2]) if len(sys.argv) > 2 else 4
        if time_quantum <= 0:
            raise ValueError
    except ValueError:
        print("Error: quantum pozitif bir tam sayı olmalı.")
        return

    if interactive:
        processes = read_processes_interactive()
        print()
    elif random_count is not None:
        from generator import generate_processes
        try:
            n = int(random_count)
            s = int(seed) if seed is not None else None
            processes = generate_processes(count=n, seed=s)
        except ValueError as e:
            print(f"Error: {e}")
            return
        print(f"{n} süreç rastgele üretildi (seed={s}):\n")
    else:
        try:
            processes = read_processes(filename)
        except InputValidationError as e:
            print(f"Error: {filename} dosyasında {len(e.errors)} girdi hatası var:")
            for hata in e.errors:
                print(f"  - {hata}")
            return
        print("Processler başarıyla okundu:\n")

    for p in processes:
        print(p)
    print()

    results = run_all(processes, time_quantum)
    for result in results:
        print(f"\n=== {result.algorithm_name} ===")
        print(result.gantt_chart)
        print_process_table(result)

    print()
    print_comparison(results)

    best = best_algorithm(results)
    print(f"\nEn düşük ortalama bekleme süresi: {best.algorithm_name} ({best.avg_waiting_time:.2f})")

    if len(sys.argv) > 3:
        save_results_csv(results, sys.argv[3])
        print(f"Sonuçlar kaydedildi: {sys.argv[3]}")

    if graph:
        from visualizer import plot_all_gantts, plot_metrics_comparison
        plot_all_gantts(results)
        plot_metrics_comparison(results)


if __name__ == "__main__":
    main()