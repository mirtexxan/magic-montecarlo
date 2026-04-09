from __future__ import annotations

import random
from pathlib import Path
from tkinter import BooleanVar, END, LEFT, RIGHT, W, Button, Checkbutton, Entry, Frame, Label, StringVar, Text, Tk, Toplevel, filedialog
from tkinter import messagebox
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from config_manager import ConfigManager
from montecarlo import MonteCarloEngine, TripletNonOverlappingToroidalTest, TripletOverlappingTest


SETTINGS_PATH = Path(__file__).resolve().parent.parent / "settings.json"
TRIPLET_MODE_VALUES = {
    "non_overlapping_toroidal": "Non sovrapposte toroidali (media 3 fasi)",
    "overlapping": "Sovrapposte",
}
TRIPLET_LABEL_TO_MODE = {label: key for key, label in TRIPLET_MODE_VALUES.items()}


class App:
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title("Magic Monte Carlo Checker")
        self.root.geometry("1280x900")
        self.root.minsize(1220, 860)

        self.config_manager = ConfigManager(SETTINGS_PATH)
        self.settings = self.config_manager.load()

        self.sequence_var = StringVar()
        self.loaded_file_var = StringVar(value="File: nessuno")
        self.sim_count_var = StringVar(value=str(self.settings["simulation_count"]))
        self.alpha_var = StringVar(value=str(self.settings["alpha"]))
        self.seed_var = StringVar(value=str(self.settings["random_seed"]))
        self.show_two_tailed_var = BooleanVar(value=bool(self.settings["show_two_tailed_pvalue"]))
        self.triplet_mode_var = StringVar(
            value=self._mode_to_label(self._normalize_triplet_mode(str(self.settings["triplet_mode"])))
        )

        self.progress_var = StringVar(value="Simulazioni: 0/0 (0%)")
        self.verdict_banner_var = StringVar(value="Verdetto: in attesa")
        self.results_label_var = StringVar(value="Inserisci la sequenza e premi 'Esegui'.")
        self.details_text = "Nessun dettaglio disponibile."

        self._build_layout()

    def _build_layout(self) -> None:
        top = Frame(self.root, padx=12, pady=10)
        top.pack(fill="x")

        header = Label(top, text="Magic Deck Randomness Checker", font=("Segoe UI", 16, "bold"))
        header.pack(side=LEFT)

        version_badge = Label(
            top,
            text=f"versione {self.settings['app_version']}",
            font=("Segoe UI", 10, "bold"),
            bg="#224466",
            fg="white",
            padx=10,
            pady=3,
        )
        version_badge.pack(side=RIGHT)

        help_frame = Frame(self.root, padx=12, pady=0)
        help_frame.pack(fill="x", pady=(0, 4))
        Label(
            help_frame,
            text="Inserisci a mano la sequenza, oppure carica un file, oppure genera una sequenza casuale col dado.",
            font=("Segoe UI", 9, "bold"),
            fg="#334155",
            anchor=W,
            justify=LEFT,
        ).pack(anchor=W)
        Label(
            help_frame,
            text="T = Terra (land)   •   M = Magia / non-terra (spell, creatura...)   •   Esempio: TTMMMTMM...   •   Sono accettate solo lettere T e M, maiuscole o minuscole.",
            font=("Segoe UI", 8),
            fg="#666666",
            anchor=W,
            justify=LEFT,
        ).pack(anchor=W, pady=(2, 0))

        input_frame = Frame(self.root, padx=12, pady=8)
        input_frame.pack(fill="x")

        Label(input_frame, text="Sequenza (solo T/M):", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky=W)
        self.sequence_entry = Entry(input_frame, textvariable=self.sequence_var, width=95)
        self.sequence_entry.grid(row=0, column=1, columnspan=6, sticky=W, padx=8)
        Button(input_frame, text="Carica da file", command=self.load_sequence_from_file, width=16).grid(row=0, column=7, sticky=W)
        Button(input_frame, text="🎲", command=self._open_random_sequence_dialog, width=4, font=("Segoe UI", 12)).grid(row=0, column=8, sticky=W, padx=4)

        Label(input_frame, text="Simulazioni").grid(row=1, column=0, sticky=W, pady=6)
        Entry(input_frame, textvariable=self.sim_count_var, width=12).grid(row=1, column=1, sticky=W)

        Label(input_frame, text="Alpha").grid(row=1, column=2, sticky=W)
        Entry(input_frame, textvariable=self.alpha_var, width=8).grid(row=1, column=3, sticky=W)

        Label(input_frame, text="Triplette").grid(row=1, column=4, sticky=W)
        mode_combo = ttk.Combobox(
            input_frame,
            textvariable=self.triplet_mode_var,
            values=list(TRIPLET_MODE_VALUES.values()),
            width=18,
            state="readonly",
        )
        mode_combo.grid(row=1, column=5, sticky=W)

        Label(input_frame, text="Seed (opzionale)").grid(row=2, column=0, sticky=W)
        Entry(input_frame, textvariable=self.seed_var, width=16).grid(row=2, column=1, sticky=W)

        Checkbutton(
            input_frame,
            text="Mostra p-value due code",
            variable=self.show_two_tailed_var,
        ).grid(row=2, column=2, columnspan=3, sticky=W)

        Label(input_frame, textvariable=self.loaded_file_var, fg="#444444").grid(row=3, column=0, columnspan=9, sticky=W, pady=4)

        button_frame = Frame(self.root, padx=12, pady=6)
        button_frame.pack(fill="x")

        Button(button_frame, text="Esegui", command=self.run_analysis, width=18).pack(side=LEFT)
        Button(button_frame, text="Salva settings", command=self.save_settings, width=18).pack(side=LEFT, padx=8)
        Button(button_frame, text="Pulisci", command=self.clear_sequence, width=14).pack(side=LEFT)

        result_frame = Frame(self.root, padx=12, pady=6)
        result_frame.pack(fill="x")
        self.verdict_banner = Label(
            result_frame,
            textvariable=self.verdict_banner_var,
            justify=LEFT,
            anchor=W,
            font=("Segoe UI", 11, "bold"),
            bg="#eceff1",
            fg="#1f2933",
            padx=10,
            pady=6,
        )
        self.verdict_banner.pack(fill="x", pady=(0, 6))
        Label(
            result_frame,
            textvariable=self.progress_var,
            justify=LEFT,
            anchor=W,
            font=("Segoe UI", 9, "bold"),
        ).pack(fill="x")
        self.progress_bar = ttk.Progressbar(result_frame, orient="horizontal", mode="determinate", maximum=100)
        self.progress_bar.pack(fill="x", pady=(2, 6))
        Label(
            result_frame,
            textvariable=self.results_label_var,
            justify=LEFT,
            anchor=W,
            font=("Consolas", 10),
        ).pack(fill="x")
        self.details_button = Button(
            result_frame,
            text="Mostra dettagli...",
            command=self._show_details_dialog,
            width=18,
            state="disabled",
        )
        self.details_button.pack(anchor=W, pady=(6, 0))

        plot_frame = Frame(self.root, padx=12, pady=8)
        plot_frame.pack(fill="both", expand=True)

        self.figure = Figure(figsize=(10, 5), dpi=100)
        self.ax_pmf = self.figure.add_subplot(121)
        self.ax_cdf = self.figure.add_subplot(122)
        self._reset_plot()
        self.figure.tight_layout()

        self.canvas = FigureCanvasTkAgg(self.figure, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def _parse_settings(self) -> dict:
        try:
            simulation_count = int(self.sim_count_var.get().strip())
            alpha = float(self.alpha_var.get().strip())

            seed_raw = self.seed_var.get().strip()
            random_seed = int(seed_raw) if seed_raw else None

            show_two = bool(self.show_two_tailed_var.get())
            triplet_mode_input = self.triplet_mode_var.get().strip()
            triplet_mode = self._label_to_mode(triplet_mode_input)

            if simulation_count <= 0:
                raise ValueError("Simulazioni deve essere > 0")
            if not (0.0 < alpha < 1.0):
                raise ValueError("Alpha deve essere tra 0 e 1")
            if triplet_mode not in TRIPLET_MODE_VALUES:
                raise ValueError("Modalita triplette non valida")

            return {
                "app_version": self.settings["app_version"],
                "simulation_count": simulation_count,
                "alpha": alpha,
                "random_seed": "" if random_seed is None else str(random_seed),
                "show_two_tailed_pvalue": show_two,
                "triplet_mode": triplet_mode,
                "_random_seed_runtime": random_seed,
            }
        except ValueError as exc:
            raise ValueError(f"Errore settings: {exc}") from exc

    def _validate_sequence(self, sequence: str) -> None:
        if not sequence:
            raise ValueError("La sequenza e vuota.")
        invalid = [c for c in sequence if c not in {"T", "M"}]
        if invalid:
            raise ValueError("La sequenza puo contenere solo T e M.")

        if len(sequence) < 3:
            raise ValueError("La sequenza deve avere almeno 3 carte per il test a triplette.")

    @staticmethod
    def _extract_tm_sequence(raw_text: str) -> str:
        filtered = [c for c in raw_text.upper() if c in {"T", "M"}]
        return "".join(filtered)

    def _open_random_sequence_dialog(self) -> None:
        dialog = Toplevel(self.root)
        dialog.title("Genera sequenza casuale 🎲")
        dialog.resizable(False, False)
        dialog.grab_set()

        outer = Frame(dialog, padx=20, pady=14)
        outer.pack()

        Label(outer, text="Carte totali nel mazzo:", font=("Segoe UI", 10)).grid(row=0, column=0, sticky=W, pady=5)
        deck_var = StringVar(value="60")
        Entry(outer, textvariable=deck_var, width=8).grid(row=0, column=1, sticky=W, padx=10)

        Label(outer, text="Numero di terre:", font=("Segoe UI", 10)).grid(row=1, column=0, sticky=W, pady=5)
        land_var = StringVar(value="22")
        Entry(outer, textvariable=land_var, width=8).grid(row=1, column=1, sticky=W, padx=10)

        def _generate() -> None:
            try:
                deck_size = int(deck_var.get().strip())
                land_count = int(land_var.get().strip())
                if deck_size < 3:
                    raise ValueError("Il mazzo deve avere almeno 3 carte.")
                if land_count < 0 or land_count > deck_size:
                    raise ValueError("Il numero di terre deve essere tra 0 e il totale carte.")
            except ValueError as exc:
                messagebox.showerror("Errore", str(exc), parent=dialog)
                return

            positions = set(random.sample(range(deck_size), land_count))
            seq = "".join("T" if i in positions else "M" for i in range(deck_size))
            self.sequence_var.set(seq)
            self.loaded_file_var.set(
                f"File: nessuno  |  Sequenza casuale generata: {deck_size} carte, {land_count} terre"
            )
            dialog.destroy()

        btn_frame = Frame(dialog, padx=20, pady=10)
        btn_frame.pack()
        Button(btn_frame, text="Genera", command=_generate, width=12).pack(side=LEFT, padx=4)
        Button(btn_frame, text="Annulla", command=dialog.destroy, width=12).pack(side=LEFT, padx=4)

        dialog.bind("<Return>", lambda _e: _generate())
        dialog.bind("<Escape>", lambda _e: dialog.destroy())

    def load_sequence_from_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Seleziona file sequenza",
            initialdir=str(Path.cwd()),
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not file_path:
            return

        try:
            raw = Path(file_path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raw = Path(file_path).read_text(encoding="latin-1")

        sequence = self._extract_tm_sequence(raw)
        if not sequence:
            messagebox.showerror("Errore", "Il file non contiene caratteri T/M.")
            return

        self.sequence_var.set(sequence)
        self.loaded_file_var.set(f"File: {file_path} | Carte lette: {len(sequence)}")
        self.results_label_var.set("Sequenza caricata da file. Pronto per eseguire l'analisi.")

    def save_settings(self) -> None:
        try:
            parsed = self._parse_settings()
            to_store = dict(parsed)
            to_store.pop("_random_seed_runtime", None)
            self.config_manager.save(to_store)
            self.settings = self.config_manager.load()
            self.results_label_var.set("Settings salvati con successo.")
        except ValueError as exc:
            messagebox.showerror("Errore", str(exc))

    def clear_sequence(self) -> None:
        self.sequence_entry.delete(0, END)
        self.loaded_file_var.set("File: nessuno")
        self.verdict_banner_var.set("Verdetto: in attesa")
        self.verdict_banner.configure(bg="#eceff1", fg="#1f2933")
        self.progress_var.set("Simulazioni: 0/0 (0%)")
        self.progress_bar["value"] = 0
        self.results_label_var.set("Input pulito.")
        self.details_text = "Nessun dettaglio disponibile."
        self.details_button.configure(state="disabled")
        self._reset_plot()
        self.canvas.draw()

    def _show_details_dialog(self) -> None:
        dialog = Toplevel(self.root)
        dialog.title("Dettagli statistici")
        dialog.geometry("760x520")
        dialog.minsize(640, 420)

        outer = Frame(dialog, padx=12, pady=12)
        outer.pack(fill="both", expand=True)

        Label(
            outer,
            text="Dettagli completi dell'analisi",
            font=("Segoe UI", 10, "bold"),
            anchor=W,
            justify=LEFT,
        ).pack(anchor=W, pady=(0, 8))

        text_frame = Frame(outer)
        text_frame.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(text_frame, orient="vertical")
        details_box = Text(
            text_frame,
            wrap="word",
            font=("Consolas", 10),
            yscrollcommand=scrollbar.set,
            padx=10,
            pady=10,
        )
        scrollbar.config(command=details_box.yview)
        scrollbar.pack(side=RIGHT, fill="y")
        details_box.pack(side=LEFT, fill="both", expand=True)

        details_box.insert("1.0", self.details_text)
        details_box.configure(state="disabled")

        Button(outer, text="Chiudi", command=dialog.destroy, width=12).pack(anchor="e", pady=(10, 0))

    @staticmethod
    def _build_test_from_mode(triplet_mode: str):
        if triplet_mode == "overlapping":
            return TripletOverlappingTest()
        return TripletNonOverlappingToroidalTest()

    @staticmethod
    def _normalize_triplet_mode(triplet_mode: str) -> str:
        # Backward compatibility: old setting maps to the robust toroidal mode.
        if triplet_mode == "non_overlapping":
            return "non_overlapping_toroidal"
        return triplet_mode

    @staticmethod
    def _mode_to_label(triplet_mode: str) -> str:
        return TRIPLET_MODE_VALUES.get(triplet_mode, TRIPLET_MODE_VALUES["non_overlapping_toroidal"])

    @staticmethod
    def _label_to_mode(mode_or_label: str) -> str:
        normalized = App._normalize_triplet_mode(mode_or_label)
        if normalized in TRIPLET_MODE_VALUES:
            return normalized
        return TRIPLET_LABEL_TO_MODE.get(mode_or_label, "non_overlapping_toroidal")

    def run_analysis(self) -> None:
        try:
            parsed = self._parse_settings()
            sequence = self._extract_tm_sequence(self.sequence_var.get())
            self._validate_sequence(sequence)
            inferred_deck_size = len(sequence)
            inferred_land_count = sequence.count("T")
            inferred_spell_count = inferred_deck_size - inferred_land_count
            selected_mode = parsed["triplet_mode"]
            test = self._build_test_from_mode(selected_mode)
            engine = MonteCarloEngine(tests=[test])

            self.progress_bar["value"] = 0
            self.progress_var.set(f"Simulazioni: 0/{parsed['simulation_count']} (0%)")
            self.results_label_var.set("Analisi in corso...")
            self.root.update_idletasks()

            def on_progress(done: int, total: int) -> None:
                percent = int((done * 100) / total)
                self.progress_bar["value"] = percent
                self.progress_var.set(f"Simulazioni: {done}/{total} ({percent}%)")
                self.root.update_idletasks()

            results = engine.run_all(
                sequence=sequence,
                simulation_count=parsed["simulation_count"],
                alpha=parsed["alpha"],
                random_seed=parsed["_random_seed_runtime"],
                progress_callback=on_progress,
            )

            result = results[0]
            self._render_plot(result)
            self._render_text(
                result,
                parsed["simulation_count"],
                parsed["show_two_tailed_pvalue"],
                inferred_deck_size,
                inferred_land_count,
                inferred_spell_count,
                selected_mode,
                test.__class__.__name__,
            )
            self._render_alert_summary(result)
            self.progress_bar["value"] = 100
            self.progress_var.set(
                f"Simulazioni: {parsed['simulation_count']}/{parsed['simulation_count']} (100%)"
            )
        except ValueError as exc:
            messagebox.showerror("Errore", str(exc))

    def _render_alert_summary(self, result) -> None:
        anomaly_index_pct = (1.0 - result.p_right) * 100.0

        if result.p_right < result.alpha:
            self.verdict_banner_var.set("ALLERTA ALTA: sequenza statisticamente anomala")
            self.verdict_banner.configure(bg="#8b1d1d", fg="white")
            messagebox.showwarning(
                "Allerta Mana Weaving",
                f"Indice statistico di anomalia (1 - p-value): {anomaly_index_pct:.9f}%\n\n"
                f"p-value coda destra: {result.p_right:.6f} (alpha={result.alpha:.4f})\n"
                "Nota: e un indice statistico, non una probabilita assoluta di manipolazione.",
            )
        else:
            self.verdict_banner_var.set("Compatibile con casualita secondo il test selezionato")
            self.verdict_banner.configure(bg="#1f7a3a", fg="white")
            messagebox.showinfo(
                "Esito Analisi",
                "Sequenza compatibile con mescolamento casuale secondo il test selezionato.\n"
                "Nota: e un indice statistico, non una probabilita assoluta di manipolazione.",
            )

    def _render_text(
        self,
        result,
        simulation_count: int,
        show_two_tailed: bool,
        inferred_deck_size: int,
        inferred_land_count: int,
        inferred_spell_count: int,
        selected_mode: str,
        selected_test_class: str,
    ) -> None:
        blocks = len(result.simulated_stats) and max(result.pmf.keys())
        used_cards = (inferred_deck_size // 3) * 3
        discarded_tail = inferred_deck_size - used_cards
        mode_label = TRIPLET_MODE_VALUES.get(selected_mode, selected_mode)
        summary = [
            f"Test: {result.test_name}",
            f"Modalita: {mode_label}",
            f"Mazzo letto: {inferred_deck_size} carte | {inferred_land_count} terre | {inferred_spell_count} non-terre",
            f"K osservato: {result.observed_stat}",
            f"p-value coda destra: {result.p_right:.6f}",
            f"Indice statistico di anomalia (1 - p-value): {(1.0 - result.p_right) * 100.0:.9f}%",
        ]
        details = [
            f"Test: {result.test_name}",
            f"Backend test class: {selected_test_class}",
            f"Modalita scelta: {mode_label}",
            f"Statistica osservata K = {result.observed_stat} blocchi 2M+1T",
            f"Simulazioni Monte Carlo: {simulation_count}",
            f"Composizione inferita dalla sequenza: N={inferred_deck_size}, T={inferred_land_count}, M={inferred_spell_count}",
            f"p-value coda destra P(K >= K_obs): {result.p_right:.6f}",
            f"Indice statistico di anomalia (1 - p-value): {(1.0 - result.p_right) * 100.0:.9f}%",
        ]
        if selected_mode == "non_overlapping_toroidal":
            k_max = inferred_deck_size // 3
            details.append(f"Blocchi per fase toroidale: {k_max} (fasi: 3)")
        else:
            k_max = max(0, inferred_deck_size - 2)
            details.append(f"Finestre sovrapposte usate: {k_max}")
        details.append(f"Saturazione K: {result.observed_stat} / {k_max} blocchi massimi")

        right_extreme = sum(1 for x in result.simulated_stats if x >= result.observed_stat)
        if right_extreme == 0:
            summary.append("Precisione limitata: nessuna simulazione ha raggiunto K osservato.")
            details.append(
                f"ATTENZIONE: nessuna delle {len(result.simulated_stats)} simulazioni ha raggiunto K_obs."
                f" P-value al floor (1/{len(result.simulated_stats)+1})."
                " Aumentare le simulazioni per maggiore precisione."
            )

        if selected_mode == "non_overlapping_toroidal" and discarded_tail > 0:
            details.append(f"Nota: {discarded_tail} carta/e finali ignorate (N non multiplo di 3).")
        if show_two_tailed:
            details.append(f"p-value due code: {result.p_two_tailed:.6f}")
        details.append(f"alpha: {result.alpha:.4f}")
        details.append(f"Verdetto: {result.verdict}")
        if blocks is not None:
            details.append(f"Intervallo K osservabile nel test: 0..{blocks}")

        self.results_label_var.set("\n".join(summary))
        self.details_text = "\n".join(details)
        self.details_button.configure(state="normal")

    def _render_plot(self, result) -> None:
        self.ax_pmf.clear()
        self.ax_cdf.clear()

        x_vals = sorted(result.pmf.keys())
        y_vals = [result.pmf[x] for x in x_vals]
        cdf_vals = [result.cdf[x] for x in x_vals]

        self.ax_pmf.bar(x_vals, y_vals, color="#4a7a8c", edgecolor="black", alpha=0.9)
        self.ax_pmf.axvline(result.observed_stat, color="#b03a2e", linestyle="--", linewidth=2)
        self.ax_pmf.set_title("Distribuzione simulata di K (PMF)")
        self.ax_pmf.set_xlabel("K = numero di triplette 2M+1T")
        self.ax_pmf.set_ylabel("Probabilita")

        self.ax_cdf.plot(x_vals, cdf_vals, marker="o", color="#355c7d")
        self.ax_cdf.axvline(result.observed_stat, color="#b03a2e", linestyle="--", linewidth=2)
        self.ax_cdf.set_title("Distribuzione cumulativa (CDF)")
        self.ax_cdf.set_xlabel("K")
        self.ax_cdf.set_ylabel("P(X <= K)")
        self.ax_cdf.set_ylim(0, 1)

        self.figure.tight_layout()
        self.canvas.draw()

    def _reset_plot(self) -> None:
        self.ax_pmf.clear()
        self.ax_cdf.clear()

        self.ax_pmf.set_title("Distribuzione simulata di K (PMF)")
        self.ax_pmf.set_xlabel("K = numero di triplette 2M+1T")
        self.ax_pmf.set_ylabel("Probabilita")
        self.ax_pmf.text(0.5, 0.5, "Nessun grafico disponibile", ha="center", va="center", transform=self.ax_pmf.transAxes, color="#666666")

        self.ax_cdf.set_title("Distribuzione cumulativa (CDF)")
        self.ax_cdf.set_xlabel("K")
        self.ax_cdf.set_ylabel("P(X <= K)")
        self.ax_cdf.set_ylim(0, 1)
        self.ax_cdf.text(0.5, 0.5, "Esegui un'analisi per vedere il grafico", ha="center", va="center", transform=self.ax_cdf.transAxes, color="#666666")


def main() -> None:
    root = Tk()
    app = App(root)
    _ = app
    root.mainloop()


if __name__ == "__main__":
    main()
