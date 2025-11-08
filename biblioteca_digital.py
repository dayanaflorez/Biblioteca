# biblioteca_digital.py
"""
Sistema de Gestion de Biblioteca Digital FESC
Archivo principal: biblioteca_digital.py

Contiene:
- Clase Libro
- Clase Usuario
- Clase Prestamo
- Clase Biblioteca (gestiona carga, prestamos, devoluciones, busquedas, estadisticas, reportes)

Requisitos: Python 3.8+
"""

import re
import json
from datetime import datetime, timedelta
from typing import List, Dict, Optional


# ---------------------------
# Clase Libro
# ---------------------------
class Libro:
    ISBN_REGEX = re.compile(r'^\d{3}-\d-\d{5}-\d{3}-\d$')
    CATEGORIAS_PERMITIDAS = {"Ficción", "Técnico", "Ciencia", "Historia", "Arte"}

    def __init__(self, isbn: str, titulo: str, autor: str,
                 año_publicacion: int, categoria: str, disponible: bool = True):
        self._isbn = None
        self._titulo = None
        self._autor = None
        self._año_publicacion = None
        self._categoria = None
        self._disponible = True

        # use setters for validation
        self.isbn = isbn
        self.titulo = titulo
        self.autor = autor
        self.año_publicacion = año_publicacion
        self.categoria = categoria
        self.disponible = disponible

    # ISBN
    @property
    def isbn(self) -> str:
        return self._isbn

    @isbn.setter
    def isbn(self, value: str):
        if not isinstance(value, str) or not Libro.ISBN_REGEX.match(value.strip()):
            raise ValueError(f"ISBN inválido (debe cumplir XXX-X-XXXXX-XXX-X): {value}")
        self._isbn = value.strip()

    # titulo
    @property
    def titulo(self) -> str:
        return self._titulo

    @titulo.setter
    def titulo(self, value: str):
        if not value or not isinstance(value, str):
            raise ValueError("Título inválido.")
        self._titulo = value.strip()

    # autor
    @property
    def autor(self) -> str:
        return self._autor

    @autor.setter
    def autor(self, value: str):
        if not value or not isinstance(value, str):
            raise ValueError("Autor inválido.")
        self._autor = value.strip()

    # año_publicacion
    @property
    def año_publicacion(self) -> int:
        return self._año_publicacion

    @año_publicacion.setter
    def año_publicacion(self, value: int):
        try:
            year = int(value)
        except Exception:
            raise ValueError("Año de publicación debe ser un número.")
        if year < 1900 or year > 2025:
            raise ValueError("Año de publicación fuera del rango permitido (1900-2025).")
        self._año_publicacion = year

    # categoria
    @property
    def categoria(self) -> str:
        return self._categoria

    @categoria.setter
    def categoria(self, value: str):
        if not isinstance(value, str) or value.strip() not in Libro.CATEGORIAS_PERMITIDAS:
            raise ValueError(f"Categoría inválida. Permitidas: {sorted(Libro.CATEGORIAS_PERMITIDAS)}")
        self._categoria = value.strip()

    # disponible
    @property
    def disponible(self) -> bool:
        return self._disponible

    @disponible.setter
    def disponible(self, value: bool):
        self._disponible = bool(value)

    def prestar(self):
        if not self.disponible:
            raise RuntimeError("El libro no está disponible para préstamo.")
        self.disponible = False

    def devolver(self):
        self.disponible = True

    def to_dict(self) -> Dict:
        return {
            "isbn": self.isbn,
            "titulo": self.titulo,
            "autor": self.autor,
            "año_publicacion": self.año_publicacion,
            "categoria": self.categoria,
            "disponible": self.disponible
        }

    def __str__(self):
        return f"{self.titulo} ({self.autor}) - {self.isbn} - {self.categoria} - {'Disponible' if self.disponible else 'Prestado'}"


# ---------------------------
# Clase Usuario
# ---------------------------
class Usuario:
    _next_id = 1000
    EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

    def __init__(self, nombre: str, email: str):
        self._id = Usuario._generate_id()
        self.nombre = nombre
        self.email = email
        self.fecha_registro = datetime.now()
        self.prestados: List[str] = []  # lista de ISBNs
        # Limite de prestamos por usuario
        self._limite = 3

    @classmethod
    def _generate_id(cls) -> int:
        id_ = cls._next_id
        cls._next_id += 1
        return id_

    @property
    def id(self) -> int:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, v: str):
        if not v or not isinstance(v, str):
            raise ValueError("Nombre de usuario inválido.")
        self._nombre = v.strip()

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str):
        if not isinstance(value, str) or not Usuario.EMAIL_REGEX.match(value.strip()):
            raise ValueError("Email inválido.")
        self._email = value.strip()

    def puede_prestar(self) -> bool:
        return len(self.prestados) < self._limite

    def registrar_prestamo(self, isbn: str):
        if not self.puede_prestar():
            raise RuntimeError("El usuario ha alcanzado el límite máximo de libros prestados.")
        self.prestados.append(isbn)

    def registrar_devolucion(self, isbn: str):
        if isbn in self.prestados:
            self.prestados.remove(isbn)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "nombre": self.nombre,
            "email": self.email,
            "fecha_registro": self.fecha_registro.isoformat(),
            "prestados": list(self.prestados)
        }

    def __str__(self):
        return f"Usuario {self.id} - {self.nombre} ({self.email})"


# ---------------------------
# Clase Prestamo
# ---------------------------
class Prestamo:
    PERIODO_DIAS = 14
    VALOR_MULTA_POR_DIA = 500  # moneda arbitraria

    ESTADOS = {"Activo", "Devuelto", "Vencido"}

    def __init__(self, usuario_id: int, isbn: str, fecha_prestamo: Optional[datetime] = None):
        self.usuario_id = usuario_id
        self.isbn = isbn
        self.fecha_prestamo = fecha_prestamo or datetime.now()
        self.fecha_devolucion: Optional[datetime] = None
        self.estado: str = "Activo"

    def dias_prestado(self) -> int:
        end = self.fecha_devolucion or datetime.now()
        delta = end - self.fecha_prestamo
        return max(0, delta.days)

    def calcular_multa(self) -> int:
        dias = self.dias_prestado()
        retraso = max(0, dias - Prestamo.PERIODO_DIAS)
        return retraso * Prestamo.VALOR_MULTA_POR_DIA

    def marcar_devuelto(self, fecha: Optional[datetime] = None):
        self.fecha_devolucion = fecha or datetime.now()
        self.estado = "Devuelto"

    def comprobar_vencido(self):
        if self.estado == "Activo":
            if (datetime.now() - self.fecha_prestamo).days > Prestamo.PERIODO_DIAS:
                self.estado = "Vencido"

    def to_dict(self) -> Dict:
        return {
            "usuario_id": self.usuario_id,
            "isbn": self.isbn,
            "fecha_prestamo": self.fecha_prestamo.isoformat(),
            "fecha_devolucion": self.fecha_devolucion.isoformat() if self.fecha_devolucion else None,
            "estado": self.estado,
            "multa_actual": self.calcular_multa()
        }

    def __str__(self):
        return f"Prestamo {self.isbn} por Usuario {self.usuario_id} - Estado: {self.estado}"


# ---------------------------
# Clase Biblioteca
# ---------------------------
class Biblioteca:
    def __init__(self, datos_json_path: Optional[str] = None):
        self.libros: Dict[str, Libro] = {}   # key = ISBN
        self.usuarios: Dict[int, Usuario] = {}  # key = id
        self.prestamos: List[Prestamo] = []
        if datos_json_path:
            try:
                self.cargar_desde_json(datos_json_path)
            except Exception as e:
                print(f"[Aviso] No se pudo cargar JSON al inicializar: {e}")

    # Carga de datos
    def cargar_desde_json(self, path: str):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Esperamos que el JSON pueda contener 'libros' y 'usuarios' opcionalmente
        libros_data = data.get("libros") if isinstance(data, dict) else None
        usuarios_data = data.get("usuarios") if isinstance(data, dict) else None

        if isinstance(data, list):
            libros_data = data  # suponer que es lista de libros
        if not libros_data:
            libros_data = []

        # Cargar libros
        for b in libros_data:
            try:
                isbn = b.get("isbn") or b.get("ISBN") or ""
                titulo = b.get("titulo") or b.get("titulo") or b.get("title") or ""
                autor = b.get("autor") or b.get("author") or ""
                año = b.get("año_publicacion") or b.get("año") or b.get("year") or 2000
                categoria = b.get("categoria") or b.get("categoria") or b.get("category") or "Ficción"
                disponible = b.get("disponible", True)
                libro = Libro(isbn=isbn, titulo=titulo, autor=autor,
                              año_publicacion=int(año), categoria=categoria, disponible=bool(disponible))
                self.libros[libro.isbn] = libro
            except Exception as e:
                print(f"[Advertencia] Libro omitido por datos inválidos: {b}. Error: {e}")

        # Cargar usuarios si están
        if usuarios_data:
            for u in usuarios_data:
                try:
                    nombre = u.get("nombre") or u.get("name") or "Usuario"
                    email = u.get("email") or u.get("correo") or "user@example.com"
                    usuario = Usuario(nombre=nombre, email=email)
                    # Si JSON trae id, no forzamos; dejamos autogenerado por simplicidad
                    self.usuarios[usuario.id] = usuario
                except Exception as e:
                    print(f"[Advertencia] Usuario omitido por datos inválidos: {u}. Error: {e}")

    # Busquedas flexibles: por título, autor o ISBN (parcial y case-insensitive)
    def buscar(self, termino: str) -> List[Libro]:
        term = termino.strip().lower()
        resultados = []
        for libro in self.libros.values():
            if (term in libro.titulo.lower()) or (term in libro.autor.lower()) or (term in libro.isbn.lower()):
                resultados.append(libro)
        return resultados

    # Estadisticas simples
    def estadisticas(self) -> Dict:
        total = len(self.libros)
        disponibles = sum(1 for l in self.libros.values() if l.disponible)
        prestados = total - disponibles
        por_categoria: Dict[str, int] = {}
        autores: Dict[str, int] = {}
        for l in self.libros.values():
            por_categoria[l.categoria] = por_categoria.get(l.categoria, 0) + 1
            autores[l.autor] = autores.get(l.autor, 0) + 1
        top_autores = sorted(autores.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total_libros": total,
            "disponibles": disponibles,
            "prestados": prestados,
            "por_categoria": por_categoria,
            "top_autores": top_autores
        }

    # Registrar usuario (devuelve id)
    def registrar_usuario(self, nombre: str, email: str) -> int:
        usuario = Usuario(nombre=nombre, email=email)
        self.usuarios[usuario.id] = usuario
        return usuario.id

    def obtener_usuario(self, usuario_id: int) -> Optional[Usuario]:
        return self.usuarios.get(usuario_id)

    # Prestar libro
    def prestar_libro(self, isbn: str, usuario_id: int) -> Prestamo:
        isbn = isbn.strip()
        if isbn not in self.libros:
            raise KeyError("ISBN no encontrado en la biblioteca.")
        libro = self.libros[isbn]
        usuario = self.obtener_usuario(usuario_id)
        if usuario is None:
            raise KeyError("Usuario no encontrado.")
        if not libro.disponible:
            raise RuntimeError("Libro no disponible.")
        if not usuario.puede_prestar():
            raise RuntimeError("Usuario ha alcanzado el límite de préstamos.")

        # registrar préstamo
        libro.prestar()
        usuario.registrar_prestamo(isbn)
        prestamo = Prestamo(usuario_id=usuario_id, isbn=isbn)
        self.prestamos.append(prestamo)
        return prestamo

    # Devolver libro (por usuario y isbn)
    def devolver_libro(self, isbn: str, usuario_id: int) -> Dict:
        isbn = isbn.strip()
        usuario = self.obtener_usuario(usuario_id)
        if usuario is None:
            raise KeyError("Usuario no encontrado.")
        if isbn not in self.libros:
            raise KeyError("ISBN no encontrado en la biblioteca.")

        # encontrar prestamo activo
        prestamo_obj = None
        for p in reversed(self.prestamos):  # buscar del final al principio
            if p.isbn == isbn and p.usuario_id == usuario_id and p.estado == "Activo":
                prestamo_obj = p
                break
        if prestamo_obj is None:
            raise RuntimeError("No hay un préstamo activo de ese libro para este usuario.")

        # marcar devolución
        prestamo_obj.marcar_devuelto()
        multa = prestamo_obj.calcular_multa()
        usuario.registrar_devolucion(isbn)
        libro = self.libros[isbn]
        libro.devolver()
        prestamo_obj.estado = "Devuelto"
        return {
            "multa": multa,
            "dias_prestado": prestamo_obj.dias_prestado(),
            "prestamo": prestamo_obj.to_dict()
        }

    # Revisar prestamos y actualizar estados (vencido)
    def actualizar_estados_prestamos(self):
        for p in self.prestamos:
            p.comprobar_vencido()

    # Exportar reporte mensual (resumen de prestamos en mes/año)
    def exportar_reporte_mensual(self, mes: int, año: int, filename: str) -> str:
        """
        Genera un archivo de texto con resumen de los prestamos del mes dado.
        """
        mes = int(mes)
        año = int(año)
        entradas = []
        for p in self.prestamos:
            fecha = p.fecha_prestamo
            if fecha.month == mes and fecha.year == año:
                entradas.append(p)

        # construir texto
        lines = []
        lines.append(f"REPORTE MENSUAL - {mes:02d}/{año}\n")
        lines.append(f"Total prestamos en el mes: {len(entradas)}\n")
        lines.append("\nDetalle:\n")
        for p in entradas:
            usuario = self.obtener_usuario(p.usuario_id)
            lines.append(f"- ISBN: {p.isbn} | Usuario: {usuario.nombre if usuario else p.usuario_id} "
                         f"| Fecha: {p.fecha_prestamo.isoformat()} | Estado: {p.estado} | Multa actual: {p.calcular_multa()}\n")
        # estadisticas resumidas
        stats = self.estadisticas()
        lines.append("\nEstadisticas generales de la biblioteca:\n")
        lines.append(f"Total libros: {stats['total_libros']}\n")
        lines.append(f"Disponibles: {stats['disponibles']}\n")
        lines.append(f"Prestados: {stats['prestados']}\n")
        # guardar
        with open(filename, "w", encoding="utf-8") as f:
            f.writelines(lines)
        return filename

    # Listar prestamos (opcional filtro por usuario)
    def listar_prestamos(self, usuario_id: Optional[int] = None) -> List[Dict]:
        lista = []
        for p in self.prestamos:
            if usuario_id is None or p.usuario_id == usuario_id:
                lista.append(p.to_dict())
        return lista

    # Añadir libro manualmente (útil para pruebas)
    def agregar_libro(self, isbn: str, titulo: str, autor: str, año: int, categoria: str, disponible: bool = True):
        libro = Libro(isbn=isbn, titulo=titulo, autor=autor, año_publicacion=año, categoria=categoria, disponible=disponible)
        self.libros[libro.isbn] = libro
        return libro

    # Guardar estado de biblioteca (exportar libros y usuarios a JSON)
    def guardar_a_json(self, path: str):
        data = {
            "libros": [l.to_dict() for l in self.libros.values()],
            "usuarios": [u.to_dict() for u in self.usuarios.values()],
            "prestamos": [p.to_dict() for p in self.prestamos]
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return path


# ---------------------------
# Ejemplo de uso (cuando se ejecuta directamente)
# ---------------------------
def ejemplo_rapido():
    """
    Ejemplo ampliado:
    - Crea varios libros y usuarios
    - Realiza varios prestamos
    - Devuelve algunos (on-time), y uno con retraso para generar multa
    - Genera reportes para el mes actual y para el mes del prestamo atrasado
    - Guarda el estado a JSON
    """
    print("=== Ejemplo rapido ampliado de Biblioteca Digital ===")
    b = Biblioteca()

    # 1) Agregar varios libros
    libros_a_agregar = [
        ("123-4-12345-678-9", "Introduccion a Python", "Autor A", 2020, "Técnico"),
        ("978-1-00000-111-2", "Historia Universal", "Autor H", 2015, "Historia"),
        ("111-2-54321-999-0", "Fundamentos de Matematica", "M. Perez", 2018, "Ciencia"),
        ("222-3-12345-001-3", "Arte y Sociedad", "L. Gomez", 2005, "Arte"),
        ("333-4-98765-432-1", "Algoritmos Avanzados", "Ing. Rojas", 2021, "Técnico"),
        ("444-5-11111-222-4", "Ficcion Moderna", "C. Lopez", 2010, "Ficción"),
        ("555-6-22222-333-5", "Historia de la Ciencia", "D. Marin", 1999, "Historia"),
        ("666-7-33333-444-6", "Ciencia para Todos", "E. Torres", 2012, "Ciencia"),
        ("777-8-44444-555-7", "Talleres de Arte", "M. Ruiz", 2008, "Arte"),
        ("888-9-55555-666-8", "Programacion Práctica", "S. Vega", 2022, "Técnico"),
    ]
    for isbn, titulo, autor, año, categoria in libros_a_agregar:
        try:
            b.agregar_libro(isbn, titulo, autor, año, categoria, True)
        except Exception as e:
            print(f"Error agregando libro {titulo}: {e}")

    print(f"Libros totales en biblioteca: {len(b.libros)}")

    # 2) Registrar varios usuarios
    usuarios_info = [
        ("Juan Perez", "juan.perez@example.com"),
        ("Ana Gomez", "ana.gomez@example.com"),
        ("Luis Martinez", "luis.martinez@example.co"),
        ("Marta Ruiz", "marta.ruiz@mail.com"),
        ("Pablo Torres", "pablo.torres@mail.com"),
    ]
    user_ids = []
    for nombre, email in usuarios_info:
        try:
            uid = b.registrar_usuario(nombre, email)
            user_ids.append(uid)
        except Exception as e:
            print(f"Error registrando usuario {nombre}: {e}")

    print("Usuarios creados:", ", ".join(map(str, user_ids)))

    # 3) Realizar prestamos (varios casos)
    prestamos_creados = []
    try:
        # Prestamos normales (sin retraso)
        prestamos_creados.append(b.prestar_libro("123-4-12345-678-9", user_ids[0]))  # Juan
        prestamos_creados.append(b.prestar_libro("978-1-00000-111-2", user_ids[1]))  # Ana
        prestamos_creados.append(b.prestar_libro("111-2-54321-999-0", user_ids[2]))  # Luis

        # Un usuario presta 2 libros
        prestamos_creados.append(b.prestar_libro("222-3-12345-001-3", user_ids[3]))  # Marta
        prestamos_creados.append(b.prestar_libro("333-4-98765-432-1", user_ids[3]))  # Marta (2do)

        # Un caso que devolvemos inmediatamente (on-time)
        p_temp = b.prestar_libro("444-5-11111-222-4", user_ids[4])  # Pablo
        prestamos_creados.append(p_temp)
        # Devolver sin retraso: ajustar fecha_prestamo a hace 5 dias y devolver
        from datetime import datetime, timedelta
        p_temp.fecha_prestamo = datetime.now() - timedelta(days=5)
        res_dev = b.devolver_libro(p_temp.isbn, p_temp.usuario_id)
        print(f"Devolucion on-time (usuario {p_temp.usuario_id}): multa={res_dev['multa']}, dias={res_dev['dias_prestado']}")

        # ---------------------
        # Caso con retraso: prestamo antiguo -> devolver y generar multa
        # ---------------------
        p_delay = b.prestar_libro("555-6-22222-333-5", user_ids[0])  # Juan again
        prestamos_creados.append(p_delay)
        # Simular prestamo hace 20 dias (retraso 6 dias => multa 6*500 = 3000)
        p_delay.fecha_prestamo = datetime.now() - timedelta(days=20)
        res_delay = b.devolver_libro(p_delay.isbn, p_delay.usuario_id)
        print(f"Devolucion con retraso (usuario {p_delay.usuario_id}): multa={res_delay['multa']}, dias={res_delay['dias_prestado']}")
    except Exception as e:
        print("Error durante prestamos/devoluciones:", e)

    # 4) Mostrar resumen de prestamos actuales
    b.actualizar_estados_prestamos()
    prestamos_list = b.listar_prestamos()
    print(f"Total prestamos registrados (incluidos devueltos): {len(prestamos_list)}")

    # 5) Generar reportes:
    from datetime import datetime
    ahora = datetime.now()
    # Reporte para mes actual
    nombre_report_actual = f"reporte_{ahora.strftime('%Y%m')}_actual.txt"
    ruta_actual = b.exportar_reporte_mensual(ahora.month, ahora.year, nombre_report_actual)
    print("Reporte mes actual generado:", ruta_actual)

    # Reporte para el mes del prestamo con retraso (si existe)
    mes_delay = (datetime.now() - timedelta(days=20)).month
    año_delay = (datetime.now() - timedelta(days=20)).year
    nombre_report_delay = f"reporte_{año_delay}{mes_delay:02d}_delay.txt"
    ruta_delay = b.exportar_reporte_mensual(mes_delay, año_delay, nombre_report_delay)
    print("Reporte mes del prestamo con retraso generado:", ruta_delay)

    # 6) Guardar estado final para inspeccionarlo después
    estado_path = "estado_biblioteca_ejemplo.json"
    b.guardar_a_json(estado_path)
    print("Estado guardado en:", estado_path)

    # 7) Mostrar estadísticas finales
    stats = b.estadisticas()
    print("Estadísticas finales:", stats)
    print("=== Fin del ejemplo ampliado ===")

if __name__ == "__main__":
    # Si ejecutas directamente este archivo, corre el ejemplo rapido
    ejemplo_rapido()
