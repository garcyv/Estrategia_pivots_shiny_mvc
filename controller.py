# controller.py
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from shiny import render, reactive
from model import FinancialModel 

class FinancialController:
    # ... (El método __init__ y get_current_ticker_symbol siguen igual) ...
    def __init__(self, model: FinancialModel):
        self.model = model

    def server(self, input, output, session):
        processed_data = reactive.value(pd.DataFrame())
        current_ticker_name = reactive.value("")

        @reactive.Calc
        def get_current_ticker_symbol():
            if input.tipo_seleccion() == "Activo predefinido":
                ticker = input.activo_predefinido()
                print(f"ticker {ticker}")
                name = self.model.ACTIVOS_PREDEFINIDOS[ticker]
                current_ticker_name.set(name)
                print(f"retorna {self.model.ACTIVOS_PREDEFINIDOS[ticker]}")
                return ticker,name
            else:
                ticker = input.ticker_personalizado()
                name = ticker
                current_ticker_name.set(name)
                return ticker, name

        @reactive.Effect
        @reactive.event(input.actualizar_grafico)
        def _():
            ticker, name = get_current_ticker_symbol()
            months = self.model.HORIZONTES[input.horizonte_temporal()]
            print(f"meses {months}")
            window_size = int(input.window_size())
            threshold = input.threshold_percent() / 100.0
            
            success = self.model.download_data(ticker, months)
            if not success and months == 12:
                months = 60
                success = self.model.download_data(ticker, months)
                if success:
                    ui.update_select(
                        "horizonte_temporal",
                        selected="5 años" # Esto cambiará visualmente el selector en la UI
                    )
                    
            if success and not self.model._data.empty:
                df_pivots = self.model.identify_pivots(window_size, threshold)
                processed_data.set(df_pivots)
            else:
                processed_data.set(pd.DataFrame())
                print(f"No se pudieron procesar los datos para {ticker}.")

        @output
        @render.plot
        def pivot_plot():
            df = processed_data.get()
            
            # Mueve toda la lógica de graficación DENTRO del bloque condicional
            # que garantiza que 'df' es válido y no está vacío.
            if df.empty or df['Smoothed_Close'].isna().all():
                fig, ax = plt.subplots(figsize=(10, 5)) # Inicializa fig aquí en el caso de error
                ax.text(0.5, 0.5, 'No hay datos suficientes o error de procesamiento.', 
                        horizontalalignment='center', verticalalignment='center', 
                        transform=ax.transAxes, fontsize=16, color='red')
                ax.axis('off') # Oculta ejes si no hay gráfico real
                return fig # Retorna la figura inmediatamente si hay error

            # Si llegamos aquí, los datos son válidos y continuamos con la lógica normal:
            fig, ax = plt.subplots(figsize=(16, 8)) # Inicializa fig aquí para el caso exitoso
            nombre_activo = current_ticker_name()

            ax.plot(df.index, df['Close'], label=f'Precio de Cierre {nombre_activo}', color='gray', alpha=0.4)
            
            # ... (Toda la lógica de plotear, scatter y formato de fechas de tu código original sigue igual aquí) ...
            if df['Pivot_High'].notna().any():
                ax.scatter(df.index, df['Pivot_High'], color='red', marker='v', s=100, label='Picos (Pivots Altos)', zorder=5)
            if df['Pivot_Low'].notna().any():
                ax.scatter(df.index, df['Pivot_Low'], color='green', marker='^', s=100, label='Valles (Pivots Bajos)', zorder=5)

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
            
            return fig # Retorna la figura normal al final

        @output
        @render.data_frame
        def data_table():
            # ... (Lógica de data_table sin cambios) ...
            df = processed_data.get()
            if df.empty:
                 return render.DataGrid(pd.DataFrame({"Info": ["Presiona 'Actualizar Gráfico' para cargar datos"]}))
            # --- LÓGICA DE FILTRADO AÑADIDA AQUÍ ---
            # Filtramos por filas donde 'Pivot_High' es mayor que 0 o 'Pivot_Low' es mayor que 0
            df_filtrada = df[(df['Pivot_High'] > 0) | (df['Pivot_Low'] > 0)]
            
            # --- LÓGICA DE ORDENAMIENTO AÑADIDA AQUÍ ---
            # Ordenamos por 'Close' de forma descendente (ascending=False)
            df_ordenada = df_filtrada.sort_values(by='Close', ascending=False)
            df_display = df_ordenada[['Close', 'Pivot_High', 'Pivot_Low']].tail(20)
 
            return render.DataGrid(df_display.round(2))

