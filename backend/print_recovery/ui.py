import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, scrolledtext

from backend.print_recovery import PrintJobManifest, PrintJobPlan, RecoveryEngine, SecondBrain


class RecoveryUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Devil Angel Recovery UI")
        self.root.geometry("900x600")
        self._build_ui()

    def _build_ui(self) -> None:
        self._build_header()
        self._build_inputs()
        self._build_action_buttons()
        self._build_advice_panel()
        self._build_output_area()

    def _build_header(self) -> None:
        header = tk.Label(
            self.root,
            text="Devil Angel Recovery Engine",
            font=("Segoe UI", 20, "bold"),
            pady=10,
        )
        header.pack()

    def _build_inputs(self) -> None:
        frame = tk.Frame(self.root, padx=16, pady=8)
        frame.pack(fill=tk.X)

        self.manifest_path = tk.StringVar(value="example_manifest.json")
        self.interrupt_after_band = tk.IntVar(value=3)
        self.state_file = tk.StringVar(value="recovery_state.json")
        self.journal_file = tk.StringVar(value="recovery_journal.json")

        self._add_labeled_entry(frame, "Manifest JSON:", self.manifest_path, browse=True)
        self._add_labeled_entry(frame, "Interrupt after band:", self.interrupt_after_band)
        self._add_labeled_entry(frame, "State file:", self.state_file, browse=True, save=True)
        self._add_labeled_entry(frame, "Journal file:", self.journal_file, browse=True, save=True)

    def _add_labeled_entry(
        self,
        parent: tk.Frame,
        label_text: str,
        variable: tk.Variable,
        browse: bool = False,
        save: bool = False,
    ) -> None:
        frame = tk.Frame(parent)
        frame.pack(fill=tk.X, pady=4)

        label = tk.Label(frame, text=label_text, width=18, anchor="w")
        label.pack(side=tk.LEFT)

        entry = tk.Entry(frame, textvariable=variable, width=60)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        if browse:
            button_text = "Save..." if save else "Browse..."
            button = tk.Button(frame, text=button_text, command=lambda: self._browse_file(variable, save=save))
            button.pack(side=tk.LEFT, padx=6)

    def _build_action_buttons(self) -> None:
        frame = tk.Frame(self.root, padx=16, pady=12)
        frame.pack(fill=tk.X)

        run_button = tk.Button(frame, text="Run Recovery", command=self._run_recovery, width=20, bg="#4a90e2", fg="white")
        run_button.pack(side=tk.LEFT, padx=10)

        clear_button = tk.Button(frame, text="Clear Output", command=self._clear_output, width=20)
        clear_button.pack(side=tk.LEFT, padx=10)

    def _build_advice_panel(self) -> None:
        frame = tk.Frame(self.root, padx=16)
        frame.pack(fill=tk.X)

        angel_frame = tk.LabelFrame(frame, text="Angel Guidance", fg="#247a2b", padx=10, pady=10)
        angel_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=4)
        self.angel_label = tk.Label(angel_frame, text="Ready to guide the recovery plan with conservative safety.", wraplength=320, justify=tk.LEFT)
        self.angel_label.pack(fill=tk.BOTH, expand=True)

        devil_frame = tk.LabelFrame(frame, text="Devil Warning", fg="#a12828", padx=10, pady=10)
        devil_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=4)
        self.devil_label = tk.Label(devil_frame, text="Ready to warn if recovery parameters may overrun or skip critical bands.", wraplength=320, justify=tk.LEFT)
        self.devil_label.pack(fill=tk.BOTH, expand=True)

    def _build_output_area(self) -> None:
        frame = tk.Frame(self.root, padx=16, pady=8)
        frame.pack(fill=tk.BOTH, expand=True)

        label = tk.Label(frame, text="Recovery output and audit log")
        label.pack(anchor="w")

        self.output = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=16, state=tk.DISABLED)
        self.output.pack(fill=tk.BOTH, expand=True)

    def _browse_file(self, variable: tk.Variable, save: bool = False) -> None:
        initial = variable.get() if variable.get() else None
        if save:
            path = filedialog.asksaveasfilename(initialfile=initial, defaultextension=".json", filetypes=[("JSON files", "*.json"), ("All files", "*")])
        else:
            path = filedialog.askopenfilename(initialfile=initial, filetypes=[("JSON files", "*.json"), ("All files", "*")])
        if path:
            variable.set(path)

    def _clear_output(self) -> None:
        self.output.config(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        self.output.config(state=tk.DISABLED)
        self.angel_label.config(text="Ready to guide the recovery plan with conservative safety.")
        self.devil_label.config(text="Ready to warn if recovery parameters may overrun or skip critical bands.")

    def _run_recovery(self) -> None:
        try:
            manifest_path = Path(self.manifest_path.get())
            interrupt_after = int(self.interrupt_after_band.get())
            state_path = Path(self.state_file.get())
            journal_path = Path(self.journal_file.get())

            manifest = PrintJobManifest.load_from(manifest_path)
            job = PrintJobPlan(
                total_bands=manifest.total_bands,
                band_height_mm=manifest.band_height_mm,
                overlap_bands=manifest.overlap_bands,
            )
            engine = RecoveryEngine(job, recovery_margin_mm=manifest.recovery_margin_mm)
            engine.attach_journal(journal_path)
            engine.attach_state(state_path)
            simulation = engine.simulate_print(interrupt_after_band=interrupt_after)
            engine.save_state(state_path)
            recovery = engine.recover_from_last_checkpoint()
            advice = SecondBrain(manifest, engine).inspect(simulation, recovery)

            self._write_output(simulation, recovery, manifest, state_path, journal_path, advice)
            self._update_advice(simulation, recovery)
        except Exception as exc:
            self._write_error(str(exc))

    def _write_output(self, simulation: dict, recovery: dict, manifest: PrintJobManifest, state_path: Path, journal_path: Path, advice: dict) -> None:
        payload = {
            "manifest": {
                "job_name": manifest.job_name,
                "total_bands": manifest.total_bands,
                "band_height_mm": manifest.band_height_mm,
                "overlap_bands": manifest.overlap_bands,
                "recovery_margin_mm": manifest.recovery_margin_mm,
            },
            "simulation": simulation,
            "recovery": recovery,
            "advice": advice,
            "state_file": str(state_path),
            "journal_file": str(journal_path),
        }
        self.output.config(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, json.dumps(payload, indent=2))
        self.output.config(state=tk.DISABLED)

    def _update_advice(self, simulation: dict, recovery: dict) -> None:
        if simulation["interrupted"]:
            angel_text = (
                "Angel: Preserve completed band data and only reprint the necessary overlap section. "
                "Avoid aggressive recovery that could waste media."
            )
            devil_text = (
                f"Devil: You interrupted after band {simulation['completed_bands'][-1]}. "
                f"Do not skip the overlap band {recovery['resume_from_band']}."
            )
        else:
            angel_text = "Angel: The job completed without interruption. Keep the final state and audit journal for verification."
            devil_text = "Devil: No interruption occurred, but verify the recovery margin and journal integrity before deploying."

        self.angel_label.config(text=angel_text)
        self.devil_label.config(text=devil_text)

    def _write_error(self, message: str) -> None:
        self.output.config(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, f"ERROR: {message}\n")
        self.output.config(state=tk.DISABLED)
        self.angel_label.config(text="Angel: Fix the input or manifest configuration before retrying.")
        self.devil_label.config(text="Devil: The recovery engine rejected the current inputs.")


def main() -> None:
    root = tk.Tk()
    RecoveryUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
