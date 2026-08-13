# app.py
# Este archivo inicia la aplicación Shiny ensamblando las piezas MVC.

from shiny import App
from model import FinancialModel
from view import FinancialView
from controller import FinancialController
import matplotlib 
# Usamos 'Agg' para asegurar que matplotlib funcione en entornos sin interfaz gráfica
matplotlib.use('Agg') 

# 1. Instanciar el Modelo (gestión de datos y lógica de negocio)
app_model = FinancialModel()

# 2. Instanciar el Controlador (lógica reactiva y manejo de eventos), pasándole el Modelo
app_controller = FinancialController(app_model)

# 3. Instanciar la Vista (solo la definición de la interfaz de usuario)
app_view = FinancialView()

# 4. Crear la aplicación Shiny combinando la UI de la Vista y la lógica de servidor del Controlador
app = App(
    app_view.ui,
    app_controller.server
)

if __name__ == "__main__":
    # Permite ejecutar la app directamente con 'python app.py' o 'shiny run'
    app.run()

