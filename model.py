# model.py
import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime
from dateutil.relativedelta import relativedelta
from scipy.signal import savgol_filter

class FinancialModel:
    ACTIVOS_PREDEFINIDOS = {
        "GC=F": "ORO",
        "^GSPC": "^S&P 500",
        "SI=F":  "PLATA",
        "BTC-USD": "BITCOIN",
        "CL=F": "PETROLEO WTI"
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
            # Crear el objeto Ticker
            print(f"ticker symbol {ticker_symbol}")
            ticker_obj = yf.Ticker(ticker_symbol)
            # df = yf.download(ticker_symbol, start=start_date, end=end_date, progress=False)
            df = ticker_obj.history(start=start_date, end=end_date, raise_errors=True)

            if df.empty:
                raise ValueError("No se encontraron datos para el ticker proporcionado.")
            self._data = df
            return True
        except Exception as e:
            print(f"Error al descargar datos: {e}")
            self._data = pd.DataFrame()
            return False

    def identify_pivots(self, window_size=20, threshold_percent=0.01):
        """Identifica picos y valles en los datos descargados."""
        if self._data.empty:
            return pd.DataFrame()

        df = self._data.copy()
        num_data_points = len(df)
        
        if window_size % 2 == 0:
            window_size += 1

        if num_data_points < window_size:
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

