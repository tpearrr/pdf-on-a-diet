"""
Pannello laterale delle impostazioni.

Contiene:
- Selettore del livello di compressione (segmented control) con descrizione.
- Selezione della modalità di salvataggio (suffisso / cartella / sovrascrivi).
- Selettore della cartella di destinazione.
- Toggle del tema (System / Dark / Light).
- Indicatore di disponibilità di Ghostscript.
"""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk
from tkinter import filedialog

from ..config import (
    COMPRESSION_PROFILES,
    CORNER_RADIUS,
    PAD,
    AppSettings,
    CompressionLevel,
    SaveMode,
)
from ..core import ghostscript


# Mappature tra etichette UI ed enum del dominio.
_LEVEL_LABELS: dict[str, CompressionLevel] = {
    profile.title: level for level, profile in COMPRESSION_PROFILES.items()
}
_LABEL_BY_LEVEL: dict[CompressionLevel, str] = {
    level: profile.title for level, profile in COMPRESSION_PROFILES.items()
}

_SAVE_LABELS: dict[str, SaveMode] = {
    'Suffisso "_compressed"': SaveMode.SUFFIX,
    "Cartella specifica": SaveMode.OUTPUT_FOLDER,
    "Sovrascrivi originali": SaveMode.OVERWRITE,
}
_SAVE_LABEL_BY_MODE: dict[SaveMode, str] = {v: k for k, v in _SAVE_LABELS.items()}


class SettingsPanel(ctk.CTkFrame):
    """
    Pannello impostazioni che aggiorna un oggetto :class:`AppSettings` condiviso.

    Args:
        master:           Widget contenitore.
        settings:         Oggetto impostazioni da aggiornare in-place.
        on_appearance:    Callback invocato al cambio tema con il nuovo valore.
    """

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        settings: AppSettings,
        on_appearance: Callable[[str], None],
        **kwargs,
    ) -> None:
        super().__init__(master, corner_radius=CORNER_RADIUS, **kwargs)
        self._settings = settings
        self._on_appearance = on_appearance

        self.grid_columnconfigure(0, weight=1)

        self._build_title()
        self._build_level_selector()
        self._build_save_options()
        self._build_appearance()
        self._build_engine_status()

    # ----------------------------------------------------------------- #
    # Costruzione sezioni
    # ----------------------------------------------------------------- #
    def _build_title(self) -> None:
        ctk.CTkLabel(
            self,
            text="Impostazioni",
            font=ctk.CTkFont(size=18, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=PAD, pady=(PAD, PAD // 2), sticky="ew")

    def _build_level_selector(self) -> None:
        ctk.CTkLabel(
            self,
            text="Livello di compressione",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=1, column=0, padx=PAD, pady=(PAD, 2), sticky="ew")

        self._level_selector = ctk.CTkSegmentedButton(
            self,
            values=list(_LEVEL_LABELS.keys()),
            command=self._on_level_change,
        )
        self._level_selector.set(_LABEL_BY_LEVEL[self._settings.level])
        self._level_selector.grid(row=2, column=0, padx=PAD, pady=4, sticky="ew")

        # Descrizione dinamica del livello selezionato.
        self._level_desc = ctk.CTkLabel(
            self,
            text=COMPRESSION_PROFILES[self._settings.level].description,
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray60"),
            anchor="w",
            justify="left",
            wraplength=240,
        )
        self._level_desc.grid(row=3, column=0, padx=PAD, pady=(2, PAD), sticky="ew")

    def _build_save_options(self) -> None:
        ctk.CTkLabel(
            self,
            text="Salvataggio",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=4, column=0, padx=PAD, pady=(PAD, 2), sticky="ew")

        self._save_var = ctk.StringVar(
            value=_SAVE_LABEL_BY_MODE[self._settings.save_mode]
        )
        for i, label in enumerate(_SAVE_LABELS):
            ctk.CTkRadioButton(
                self,
                text=label,
                variable=self._save_var,
                value=label,
                command=self._on_save_change,
            ).grid(row=5 + i, column=0, padx=PAD, pady=3, sticky="w")

        # Riga per la scelta della cartella di destinazione.
        self._folder_btn = ctk.CTkButton(
            self,
            text="Scegli cartella…",
            corner_radius=CORNER_RADIUS,
            command=self._choose_folder,
        )
        self._folder_btn.grid(row=8, column=0, padx=PAD, pady=(4, 2), sticky="ew")

        self._folder_label = ctk.CTkLabel(
            self,
            text="Nessuna cartella selezionata",
            font=ctk.CTkFont(size=11),
            text_color=("gray40", "gray60"),
            anchor="w",
            wraplength=240,
            justify="left",
        )
        self._folder_label.grid(row=9, column=0, padx=PAD, pady=(0, PAD), sticky="ew")

        self._update_folder_state()

    def _build_appearance(self) -> None:
        ctk.CTkLabel(
            self,
            text="Tema",
            font=ctk.CTkFont(size=13, weight="bold"),
            anchor="w",
        ).grid(row=10, column=0, padx=PAD, pady=(PAD, 2), sticky="ew")

        appearance = ctk.CTkOptionMenu(
            self,
            values=["System", "Dark", "Light"],
            command=self._on_appearance_change,
        )
        appearance.set(self._settings.appearance)
        appearance.grid(row=11, column=0, padx=PAD, pady=(2, PAD), sticky="ew")

    def _build_engine_status(self) -> None:
        version = ghostscript.ghostscript_version()
        if version:
            text = f"✓ Ghostscript {version}"
            color = ("#1a9c54", "#2ecc71")
        else:
            # Il suggerimento d'installazione dipende dal sistema operativo
            # (brew su macOS, installer su Windows, apt su Linux).
            text = (
                "⚠ Ghostscript non trovato (fallback pypdf)\n"
                f"{ghostscript.install_hint()}"
            )
            color = ("#c47f0a", "#f0a830")

        ctk.CTkLabel(
            self,
            text=text,
            font=ctk.CTkFont(size=11),
            text_color=color,
            anchor="w",
            wraplength=240,
            justify="left",
        ).grid(row=12, column=0, padx=PAD, pady=(PAD, PAD), sticky="ew")

    # ----------------------------------------------------------------- #
    # Handler
    # ----------------------------------------------------------------- #
    def _on_level_change(self, label: str) -> None:
        level = _LEVEL_LABELS[label]
        self._settings.level = level
        self._level_desc.configure(text=COMPRESSION_PROFILES[level].description)

    def _on_save_change(self) -> None:
        self._settings.save_mode = _SAVE_LABELS[self._save_var.get()]
        self._update_folder_state()

    def _on_appearance_change(self, value: str) -> None:
        self._settings.appearance = value
        self._on_appearance(value)

    def _choose_folder(self) -> None:
        folder = filedialog.askdirectory(title="Scegli la cartella di destinazione")
        if folder:
            self._settings.output_folder = folder
            self._folder_label.configure(text=folder)

    def _update_folder_state(self) -> None:
        """Abilita il selettore cartella solo in modalità OUTPUT_FOLDER."""
        is_folder_mode = self._settings.save_mode == SaveMode.OUTPUT_FOLDER
        state = "normal" if is_folder_mode else "disabled"
        self._folder_btn.configure(state=state)
        if self._settings.output_folder:
            self._folder_label.configure(text=self._settings.output_folder)
        else:
            self._folder_label.configure(text="Nessuna cartella selezionata")
