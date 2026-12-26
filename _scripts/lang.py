import argparse
import shutil
import sys
import textwrap

from _lang_core import (
    AbstractBackend,
    LanguageBackends,
    search_for_matching_files,
)


def parse_cli_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Permite compilar y ejecutar código escrito en distintos"
        " lenguajes, así como limpiar los archivos resultantes del proceso de"
        " compilación."
    )

    parser.add_argument(
        "file",
        action="store",
        help="Archivo de código fuente a compilar. Debe incluir la extensión"
        " del archivo.",
    )

    parser.add_argument(
        "-d",
        "--debug",
        action="store_true",
        help="Permite especificar si la build a producir debe tener símbolos"
        " de depuración. Implica que --e/-execute ejecute el programa con un"
        " depurador.",
    )

    exclude_group = parser.add_mutually_exclusive_group(required=True)
    exclude_group.add_argument(
        "-c",
        "--compile",
        action="store_true",
        help="Permite especificar que solo se desea compilar el código"
        " indicado.",
    )

    exclude_group.add_argument(
        "-e",
        "--execute",
        action="store_true",
        help="Permite especificar que se desea compilar y ejecutar el código."
        " Si se especifica junto a -d/--debug implica ejecutar el programa"
        " con un depurador.",
    )

    exclude_group.add_argument(
        "-r",
        "--remove",
        action="store_true",
        help="Permite especificar que se desean remover los archivos obtenidos"
        " como producto del proceso de compilación de un programa dado.",
    )

    args = parser.parse_args()
    if args.remove and args.debug:
        parser.error(
            "Los parámetros --remove y --debug no se pueden utilizar juntos."
        )
        sys.exit(1)

    return args


def show_compile_info(backend: AbstractBackend) -> None:
    flags_str = (
        " ".join(backend.used_compiler_flags)
        if backend.used_compiler_flags
        else "ninguno"
    )

    raw_lines = [
        f"Archivo: {backend.filename}{backend.file_extension}",
        f"Ubicación: {backend.path}",
        f"Compilador utilizado: {backend.compiler}",
        f"Parámetros de compilación: {flags_str}",
    ]

    # Obtención del ancho de la ventana de terminal actual.
    # Se utiliza un valor por defecto de 80 caracteres en caso de fallo.
    terminal_columns = shutil.get_terminal_size(fallback=(80, 24)).columns

    # Determinación de la máxima longitud de línea posible con
    # las dimensiones de terminal actuales. Se dejan 4 dígitos de
    # espacio al final con la finalidad de tener algo de espacio
    # para que los bordes se muestren bien.
    max_text_width = terminal_columns - 4

    # Ajuste de líneas que exceden el ancho de la terminal.
    wrapped_lines = []
    for line in raw_lines:
        # textwrap.wrap se encarga de dividir strings largos sin cortar
        # palabras.
        wrapped = textwrap.wrap(line, width=max_text_width)
        wrapped_lines.extend(wrapped)

    # Hay que averiguar cuál es la línea más larga, tras el ajuste
    # para que las líneas quepan dentro de las dimensiones de la
    # terminal.
    max_length = max(len(line) for line in wrapped_lines)

    # Impresión de la información deseada, propiamente formateada.
    print(f"╔{'═' * (max_length + 2)}╗")
    for line in wrapped_lines:
        print(f"║ {line.ljust(max_length)} ║")
    print(f"╚{'═' * (max_length + 2)}╝")


def main() -> None:
    args = parse_cli_arguments()
    source_code = search_for_matching_files(args.file)

    available_backend = LanguageBackends.get(source_code.suffix, None)
    if available_backend is None:
        print(
            "Se ha proporcionado un archivo que el script no sabe cómo"
            " tratar."
        )
        sys.exit(1)

    filename_stem = source_code.stem
    file_parent_path = str(source_code.parent.absolute())
    is_debug_build = bool(args.debug)

    lang_file = available_backend(
        filename=filename_stem,
        path=file_parent_path,
        debug_build=is_debug_build,
    )

    if args.compile or args.execute:
        show_compile_info(lang_file)

    if args.compile:
        lang_file.compile()
    elif args.execute:
        lang_file.execute()
    elif args.remove:
        lang_file.remove_files()


if __name__ == "__main__":
    main()
