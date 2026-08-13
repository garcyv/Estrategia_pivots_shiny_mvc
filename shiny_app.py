import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from scipy.signal import savgol_filter
from dateutil.relativedelta import relativedelta
import yfinance as yf
from datetime import datetime
from shiny import App, render, ui, reactive

# --- 1. MODELO (Model.py) ---
# La clase Model se encarga de manejar los datos, la lógica de negocio y la descarga.

class FinancialModel:
    ACTIVOS_PREDEFINIDOS = {
        "S&P 500": "^GSPC",
        "Oro": "GC=F",
        "Plata": "SI=F"
    }

    HORIZONTES = {
        "1 mes": 1,
        "6 meses": 6,
        "1 año": 12,
        "5 años": 60,
        "Más de 5 años": 120
    }

    def __init__(self):
        self._data = pd.DataFrame()
        self._ticker_symbol = ""

    def download_data(self, ticker_symbol, months_back):
        """Descarga datos financieros usando yfinance."""
        self._ticker_symbol = ticker_symbol
        end_date = datetime.now()
        start_date = end_date - relativedelta(months=months_back)
        
        print(f"DEBUG: Descargando {ticker_symbol} desde {start_date.date()} hasta {end_date.date()}")
        try:
            df = yf.download(ticker_symbol, start=start_date, end=end_date, progress=False)
            if df.empty:
                raise ValueError("No se encontraron datos para el ticker proporcionado.")
            self._data = df
            return True
        except Exception as e:
            print(f"Error al descargar datos: {e}")
            self._data = pd.DataFrame()
            return False

    def identify_pivots(self, window_size=20, threshold_percent=0.01):
        """
        Identifica picos y valles en los datos descargados. 
        Implementa la lógica que estaba en la función 'identificar_pivots'.
        """
        if self._data.empty:
            return pd.DataFrame()

        df = self._data.copy()
        num_data_points = len(df)
        
        if window_size % 2 == 0:
            window_size += 1

        if num_data_points < window_size:
            # Manejo de caso donde no hay suficientes datos para el filtro
            new_window_size = num_data_points // 2 * 2 + 1 
            window_size = max(5, new_window_size) if new_window_size >= 5 else None

            if window_size is None or num_data_points < window_size:
                 print("DEBUG: No hay suficientes datos para aplicar el filtro Savgol.")
                 df.loc[:, 'Smoothed_Close'] = np.nan
                 df.loc[:, 'Pivot_High'] = np.nan
                 df.loc[:, 'Pivot_Low'] = np.nan
                 return df

        try:
            close_smoothed = savgol_filter(df['Close'], window_size, 3) 
            df.loc[:, 'Smoothed_Close'] = close_smoothed
        except ValueError as e:
            print(f"DEBUG: Error capturado en savgol_filter: {e}")
            df.loc[:, 'Smoothed_Close'] = np.nan
            return df
        
        df.loc[:, 'Pivot_High'] = np.nan
        df.loc[:, 'Pivot_Low'] = np.nan

        price_range = df['Close'].max() - df['Close'].min()
        min_move = price_range * threshold_percent if price_range > 0 else 0

        for i in range(1, len(df) - 1):
            if df['Smoothed_Close'].iloc[i] > df['Smoothed_Close'].iloc[i-1] and df['Smoothed_Close'].iloc[i] > df['Smoothed_Close'].iloc[i+1]:
                if min_move == 0 or (df['Close'].iloc[i] - df['Close'].iloc[i-1]) > min_move or (df['Close'].iloc[i] - df['Close'].iloc[i+1]) > min_move:
                    df.loc[df.index[i], 'Pivot_High'] = df['Close'].iloc[i]

            elif df['Smoothed_Close'].iloc[i] < df['Smoothed_Close'].iloc[i-1] and df['Smoothed_Close'].iloc[i] < df['Smoothed_Close'].iloc[i+1]:
                 if min_move == 0 or (df['Close'].iloc[i-1] - df['Close'].iloc[i]) > min_move or (df['Close'].iloc[i+1] - df['Close'].iloc[i]) > min_move:
                    df.loc[df.index[i], 'Pivot_Low'] = df['Close'].iloc[i]
        
        return df

# --- 2. VISTA (View.py) ---
# La clase View define únicamente la interfaz de usuario con Shiny UI components.

class FinancialView:
    def ui(self):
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
                        choices=FinancialModel.ACTIVOS_PREDEFINIDOS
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
                    choices=FinancialModel.HORIZONTES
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

# --- 3. CONTROLADOR (Controller.py) ---
# La clase Controller maneja la lógica reactiva de Shiny, conecta la UI con el Modelo.

class FinancialController:
    def __init__(self, model: FinancialModel, view: FinancialView):
        self.model = model
        self.view = view
        self.app = App(self.view.ui, self.server)

    def server(self, input, output, session):
        # Un reactive.value para manejar el DataFrame resultante después del procesamiento
        processed_data = reactive.value(pd.DataFrame())
        current_ticker_name = reactive.value("")

        @reactive.Calc
        def get_current_ticker_symbol():
            """Calcula el ticker a usar basado en la selección del usuario."""
            if input.tipo_seleccion() == "Activo predefinido":
                name = input.activo_predefinido()
                current_ticker_name.set(name)
                return self.model.ACTIVOS_PREDEFINIDOS[name]
            else:
                ticker = input.ticker_personalizado()
                current_ticker_name.set(ticker)
                return ticker

        @reactive.Effect
        @reactive.event(input.actualizar_grafico)
        def _():
            """Función principal que se ejecuta al hacer clic en 'Actualizar Gráfico'."""
            ticker = get_current_ticker_symbol()
            months = self.model.HORIZONTES[input.horizonte_temporal()]
            window_size = int(input.window_size())
            threshold = input.threshold_percent() / 100.0

            # 1. Usar el Modelo para descargar datos
            success = self.model.download_data(ticker, months)
            
            if success and not self.model._data.empty:
                # 2. Usar el Modelo para procesar (identificar pivots)
                df_pivots = self.model.identify_pivots(window_size, threshold)
                
                # 3. Almacenar el resultado procesado en un valor reactivo
                processed_data.set(df_pivots)
            else:
                processed_data.set(pd.DataFrame())
                print(f"No se pudieron procesar los datos para {ticker}.")


        @output
        @render.plot
        def pivot_plot():
            """Renderiza el gráfico usando los datos del Modelo y la lógica de graficación."""
            df = processed_data.get()
            if df.empty or df['Smoothed_Close'].isna().all():
                plt.figure(figsize=(10, 5))
                plt.text(0.5, 0.5, 'No hay datos suficientes o error de procesamiento.', 
                         horizontalalignment='center', verticalalignment='center', 
                         transform=plt.gca().transAxes, fontsize=16, color='red')
                return plt

            fig, ax = plt.subplots(figsize=(16, 8))
            nombre_activo = current_ticker_name()

            ax.plot(df.index, df['Close'], label=f'Precio de Cierre {nombre_activo}', color='gray', alpha=0.4)
            
            if df['Pivot_High'].notna().any():
                ax.scatter(df.index, df['Pivot_High'], color='red', marker='v', s=100, label='Picos (Pivots Altos)', zorder=5)
            if df['Pivot_Low'].notna().any():
                ax.scatter(df.index, df['Pivot_Low'], color='green', marker='^', s=100, label='Valles (Pivots Bajos)', zorder=5)

            # Resto de la lógica de anotaciones y formato del gráfico (Vista/Visualización)
            picos = df[df['Pivot_High'].notna()]
            valles = df[df['Pivot_Low'].notna()]

            for idx, row in picos.iterrows():
                ax.text(idx, row['Pivot_High'] * 1.005, f'{row["Pivot_High"]:.2f}', fontsize=9, color='darkred', ha='center', va='bottom', fontweight='bold', bbox=dict(facecolor='white', alpha=0.5, edgecolor='none'))

            for idx, row in valles.iterrows():
                ax.text(idx, row['Pivot_Low'] * 0.995, f'{row["Pivot_Low"]:.2f}', fontsize=9, color='darkgreen', ha='center', va='top', fontweight='bold', bbox=dict(facecolor='white', alpha=0.5, edgecolor='none'))

            formato_fecha = mdates.DateFormatter('%Y-%m-%d')
            ax.xaxis.set_major_formatter(formato_fecha)
            
            num_days = (df.index.max() - df.index.min()).days
            if num_days < 60:
                ax.xaxis.set_major_locator(mdates.DayLocator(interval=7))
            elif num_days < 200:
                ax.xaxis.set_major_locator(mdates.DayLocator(interval=30))
            else:
                ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))

            ax.set_title(f'Identificación de Pivots - {nombre_activo}', fontsize=14)
            ax.set_xlabel('Fecha')
            ax.set_ylabel('Precio')
            ax.legend()
            ax.grid(True, linestyle='--', alpha=0.6)
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
            plt.tight_layout()
            
            return fig

        @output
        @render.data_frame
        def data_table():
            """Renderiza la tabla de datos procesados."""
            df = processed_data.get()
            if df.empty:
                 return render.DataGrid(pd.DataFrame({"Info": ["Presiona 'Actualizar Gráfico' para cargar datos"]}))
            
            # Formatear la salida para la tabla
            df_display = df[['Close', 'Pivot_High', 'Pivot_Low']].tail(20) # Mostrar solo las últimas 20 filas
            return render.DataGrid(df_display.round(2))

# --- 4. Inicialización de la Aplicación (main.py) ---

if __name__ == "__main__":
    # Instanciamos las tres partes
    model_instance = FinancialModel()
    view_instance = FinancialView()
    controller_instance = FinancialController(model_instance, view_instance)
    
    # Ejecutamos la aplicación a través del controlador
    # controller_instance.app.run() # Usar esto si ejecutas desde un script normal
    app = controller_instance.app # Exponer 'app' para shiny run/deploy
