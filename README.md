# App Biblioteca 26 (Flet + Python)

Aplicaci?n de escritorio para la base de datos **Biblioteca26** (SQL Server).

## Requisitos
- Windows, Python 3.12+
- SQL Server con scripts 1 a 8 ejecutados
- Driver ODBC de SQL Server instalado

## Instalaci?n
```bat
pip install -r requirements.txt
```

## Ejecuci?n
```bat
iniciar.bat
```
o:
```bat
python app.py
```

## Configuraci?n de conexi?n
Desde la pantalla de inicio de sesi?n usa **?Configurar conexi?n?** (se guarda en `config.json`).

## M?dulos
- Inicio de sesi?n y panel diario
- Cat?logo (libros, ejemplares, autores, categor?as, editoriales)
- Circulaci?n (pr?stamos, devoluciones, multas)
- Administraci?n (usuarios, bibliotecarios y carga masiva)

Los procedimientos almacenados del proyecto se usan cuando es posible para insertar/actualizar.
