import argparse
import sys

from _lang_core import get_backend_object, show_info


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


def main() -> None:
    args = parse_cli_arguments()
    source_code = get_backend_object(args.file, args.debug)

    if args.compile or args.execute:
        show_info(source_code)

    if args.compile:
        source_code.compile()
    elif args.execute:
        source_code.execute()
    elif args.remove:
        source_code.remove_compiled_files()


if __name__ == "__main__":
    main()
