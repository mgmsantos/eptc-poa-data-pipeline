"""Abas executivas do Painel EPTC Porto Alegre."""

from ui.tabs.corredores import render_corredores
from ui.tabs.fatores_risco import render_fatores_risco
from ui.tabs.horarios import render_horarios
from ui.tabs.visao_geral import render_visao_geral
from ui.tabs.vitimas import render_vitimas

__all__ = [
    "render_visao_geral",
    "render_fatores_risco",
    "render_corredores",
    "render_horarios",
    "render_vitimas",
]
