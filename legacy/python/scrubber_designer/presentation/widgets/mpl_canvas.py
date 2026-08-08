"""Matplotlib canvas embedded in Qt."""

from __future__ import annotations

from typing import List, Optional, Sequence

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure


class MplCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None, width: float = 5, height: float = 4, dpi: int = 100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, tight_layout=True)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.fig.patch.set_facecolor("#ffffff")
        self.ax.set_facecolor("#f8fafc")

    def plot_xy(
        self,
        series: Sequence[tuple],
        xlabel: str = "",
        ylabel: str = "",
        title: str = "",
        legend: bool = True,
    ) -> None:
        """series: list of (x, y, label, style_kwargs)."""
        self.ax.clear()
        self.ax.set_facecolor("#f8fafc")
        for item in series:
            if len(item) == 3:
                x, y, label = item
                self.ax.plot(x, y, label=label)
            else:
                x, y, label, kw = item
                self.ax.plot(x, y, label=label, **kw)
        self.ax.set_xlabel(xlabel)
        self.ax.set_ylabel(ylabel)
        self.ax.set_title(title)
        if legend:
            self.ax.legend(loc="best", fontsize=9)
        self.ax.grid(True, alpha=0.35)
        self.draw()

    def clear(self) -> None:
        self.ax.clear()
        self.draw()
