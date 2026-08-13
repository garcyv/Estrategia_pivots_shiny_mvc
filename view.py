# view.py
from shiny import ui
from model import FinancialModel # Importamos solo para acceder a las constantes de ACTIVO y HORIZONTES

class FinancialView:
    def ui(self,request):
        return ui.page_sidebar(
            ui.sidebar(
                ui.input_select(
                    "tipo_seleccion",
                    "Tipo de selección",
                    choices=["Activo predefinido", "Ticker personalizado"],
                    selected="Activo predefinido"
                ),
                ui.panel_conditional(
                    "input.tipo_seleccion === 'Activo predefinido'",
                    ui.input_select(
                        "activo_predefinido",
                        "Selecciona un activo",
                        # Invertimos para que la UI muestre el Nombre y el código sea el valor
                        choices={k: v for k, v in FinancialModel.ACTIVOS_PREDEFINIDOS.items()}
                        #choices=FinancialModel.ACTIVOS_PREDEFINIDOS 
                    )
                ),
                ui.panel_conditional(
                    "input.tipo_seleccion === 'Ticker personalizado'",
                    ui.input_text(
                        "ticker_personalizado",
                        "Introduce el Ticker (ej: AAPL, TSLA)",
                        value="GOOG"
                    )
                ),
                ui.input_select(
                    "horizonte_temporal",
                    "Horizonte Temporal",
                    choices=FinancialModel.HORIZONTES,
                    selected="1 año" # <--- CAMBIO AQUÍ: Usamos la etiqueta que corresponde a 12 meses
                ),
                ui.input_slider(
                    "window_size",
                    "Tamaño de Ventana para Suavizado (Savgol Filter)",
                    min=5,
                    max=101,
                    value=21,
                    step=2 # Debe ser impar
                ),
                ui.input_slider(
                    "threshold_percent",
                    "Porcentaje Mínimo de Movimiento para Pivot (%)",
                    min=0.0,
                    max=5.0,
                    value=0.1,
                    step=0.01
                ),
                ui.input_action_button("actualizar_grafico", "Actualizar Gráfico", class_="btn-primary")
            ),
            ui.layout_columns(
                ui.card(
                    ui.card_header("Gráfico de Pivots"),
                    ui.output_plot("pivot_plot")
                ),
                ui.card(
                    ui.card_header("Últimos datos y pivots"),
                    ui.output_data_frame("data_table")
                ),
                col_widths=(8, 4)
            ),
            title="Análisis de Pivots Financieros (MVC/POO Shiny App)"
        )
