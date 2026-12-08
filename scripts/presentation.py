"""English display labels for preserved calibration-source schemas.

Author: Ahmany Dan-Baibe Sébastien
Raw source tables and exported parameter schemas are not modified.
"""
import pandas as pd
from IPython.display import display as ipython_display
import matplotlib.pyplot as plt

LABELS = {
    'Thermique': 'Thermal', 'Hydraulique': 'Hydro', 'Solaire': 'Solar',
    'Eolien': 'Wind', 'Éolien': 'Wind', 'Pétrole': 'Oil', 'Charbon': 'Coal',
    'Pétrole (proxy thermique)': 'Oil (thermal proxy)', 'Charbon (estimé)': 'Coal (estimated)',
    'Filiere': 'Category', 'Filière': 'Category', 'Region': 'Region', 'Région': 'Region',
    'Annee': 'Year', 'Année': 'Year', 'Niveau': 'Level', 'Fichier': 'File',
    'Document': 'Document', 'Feuille': 'Worksheet', 'Source': 'Source',
    'Statut': 'Status', 'Controle': 'Check', 'Contrôle': 'Check',
    'Hypothese': 'Assumption', 'Hypothèse': 'Assumption', 'Valeur': 'Value',
    'Reference': 'Reference', 'Libelle': 'Label', 'Unite': 'Unit',
    'Ecart_GWh': 'Difference_GWh', 'Ecart_pct': 'Difference_pct',
    'Capacite_retenue_MW': 'Adopted_capacity_MW',
    'Minimum_equivalent_MW': 'Equivalent_minimum_MW',
    'Reference_GWh': 'Reference_GWh', 'Périmètre': 'Boundary',
    'Tolérance de production': 'Generation tolerance', 'Capacités': 'Capacities',
    'Convention hydraulique 400 MW': '400 MW hydropower convention',
    'Hypothèse technique': 'Technical assumption', 'Unicité des cibles': 'Unique targets',
    'estimation, ventilation thermique 2024': 'estimate using the 2024 thermal split',
    'total SENELEC 2025': 'SENELEC total, 2025',
}

def english_label(value):
    return LABELS.get(value, value) if isinstance(value, str) else value


def display(*objects, **kwargs):
    """Translate presentation labels without changing calculation objects."""
    translated = []
    for obj in objects:
        if isinstance(obj, pd.DataFrame):
            obj = obj.copy()
            obj.columns = [english_label(x) for x in obj.columns]
            obj.index = obj.index.map(english_label)
            obj.index.name = english_label(obj.index.name)
            for name in obj.select_dtypes(include=['object','string']).columns:
                obj[name] = obj[name].map(english_label)
        elif isinstance(obj, pd.Series):
            obj = obj.copy()
            obj.index = obj.index.map(english_label)
            obj.name = english_label(obj.name)
        translated.append(obj)
    return ipython_display(*translated, **kwargs)


def enable_english_figures():
    """Translate source-category labels when figures are displayed."""
    previous_show = plt.show
    def show(*args, **kwargs):
        for number in plt.get_fignums():
            for ax in plt.figure(number).axes:
                ax.set_xlabel(english_label(ax.get_xlabel()))
                ax.set_ylabel(english_label(ax.get_ylabel()))
                for axis in (ax.xaxis, ax.yaxis):
                    labels = [label.get_text() for label in axis.get_ticklabels()]
                    translated = [english_label(label) for label in labels]
                    if translated != labels:
                        axis.set_ticks(axis.get_ticklocs(), labels=translated)
                legend = ax.get_legend()
                if legend:
                    for text in legend.get_texts():
                        text.set_text(english_label(text.get_text()))
                    legend.get_title().set_text(english_label(legend.get_title().get_text()))
        return previous_show(*args, **kwargs)
    plt.show = show
