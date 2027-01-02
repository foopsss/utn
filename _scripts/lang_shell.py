# TODO
# 5. Añadir la posibilidad de recordar comandos introducidos anteriormente.
# 6. Reemplazar usos de sys.exit(1) (y un CalledProcessError en execute() de
#    AbstractBackend sin controlar) con excepciones, para que cada programa
#    pueda lidiar con ellas como resulte más conveniente.

import argparse
import functools
import inspect
import os
import shlex
import shutil
import subprocess
import sys
import textwrap

from _lang_core import (
    ADMITTED_ENVIRONMENT_VARIABLES,
    get_backend_object,
    show_info,
)

MAGENTA_ESCAPE_START = "\x1b[1;95m"
GREEN_ESCAPE_START = "\x1b[1;92m"
BOLD_ESCAPE_START = "\x1b[1;37m"
ESCAPE_END = "\x1b[0m"


class ShellSession:
    def __init__(self, file_name: str) -> None:
        self.opened_file = get_backend_object(
            source_file_name=file_name, debug_build_required=False
        )

    def _is_valid_env_var(self, env_var: str) -> bool:
        if env_var not in ADMITTED_ENVIRONMENT_VARIABLES:
            print(
                f"La variable {env_var} no es reconocida por el intérprete."
                " No tendrá efecto alguno."
            )
            print(
                "Utilice el comando 'env' para ver las variables de entorno"
                " reconocidas por el intérprete."
            )
            return False
        else:
            return True

    @functools.cache
    def _get_help_txt(self) -> list[str]:
        method_list = [
            method
            for method in dir(ShellSession)
            if callable(getattr(ShellSession, method))
            and method.startswith("do_")
        ]

        terminal_columns = shutil.get_terminal_size(fallback=(80, 24)).columns
        help_lines = []

        for method in method_list:
            # A veces los docstrings están divididos en dos líneas debido
            # a su longitud, lo que introduce los caracteres de salto de
            # línea en ellos. Es necesario removerlos.
            method_doc = inspect.getdoc(getattr(ShellSession, method)).replace(
                "\n", " "
            )
            clean_method_name = method.removeprefix("do_")
            clean_help_prefix = f"* {clean_method_name}: "
            coloured_help_prefix = (
                f"* {GREEN_ESCAPE_START}{clean_method_name}{ESCAPE_END}: "
            )

            # Primero se obtiene la línea formateada y luego se le agrega el
            # color, para que wrap() no tome los caracteres de las secuencias
            # de escape ANSI como parte de la línea.
            wrapped_help_line = textwrap.wrap(
                text=clean_help_prefix + method_doc,
                width=terminal_columns,
                subsequent_indent="  ",
            )
            wrapped_help_line[0] = wrapped_help_line[0].replace(
                clean_help_prefix, coloured_help_prefix, 1
            )

            help_lines = help_lines + wrapped_help_line

        return help_lines

    def do_info(self) -> None:
        """Método para mostrar información de compilación y depuración."""
        show_info(self.opened_file)

    def do_compile(self) -> None:
        """Método para compilar un archivo de código fuente."""
        self.do_info()
        self.opened_file.compile()

    def do_execute(self) -> None:
        """Método para compilar y ejecutar un archivo de código fuente."""
        self.do_info()
        self.opened_file.execute()

    def do_remove(self) -> None:
        """Método para remover los archivos resultantes de la compilación de
        un archivo de código fuente."""
        self.opened_file.remove_compiled_files()

    def do_debug(self) -> None:
        """Método para definir si un archivo de código fuente debe compilarse
        y ejecutarse en modo de depuración o no."""
        self.opened_file.debug_build = not self.opened_file.debug_build
        print(
            f"Estado de depuración cambiado a: {self.opened_file.debug_build}"
        )

    def do_env(self) -> None:
        """Método para listar las variables de entorno reconocidas por el
        intérprete."""
        print("Variables de entorno reconocidas por el intérprete:")
        print("")

        for var in ADMITTED_ENVIRONMENT_VARIABLES:
            print(f"* {var}")

        print("")
        print(
            "Refiérase a la documentación del intérprete para conocer el"
            " propósito de cada variable."
        )

    def do_set(self, env_var: str, env_value: str) -> None:
        """Método para asignarle valores a las variables de entorno reconocidas
        por el intérprete."""
        if self._is_valid_env_var(env_var):
            os.environ[f"{env_var}"] = env_value
            # Para asegurarme de que el valor cambió,
            # lo obtengo del sistema, en vez de utilizar
            # el provisto por el usuario.
            new_env_value = os.getenv(env_var)
            print(f"Nuevo valor de '{env_var}': {new_env_value}")

    def do_unset(self, env_var: str) -> None:
        """Método para remover el valor de una variable de entorno."""
        if self._is_valid_env_var(env_var):
            os.environ.pop(env_var, None)
            env_value = os.getenv(env_var)

            if env_value is None:
                print(f"Se ha limpiado el valor de '{env_var}' exitosamente.")
            else:
                print(
                    f"No se pudo limpiar el valor de '{env_var}' exitosamente."
                )

    def do_open(self, file_name: str) -> None:
        """Método para abrir un archivo de código fuente."""
        self.__init__(file_name)

    def do_exit(self) -> None:
        """Método para salir del programa."""
        sys.exit(0)

    def do_clear(self) -> None:
        """Método para limpiar la pantalla."""
        command = "cls" if os.name == "nt" else "clear"
        subprocess.run([command])

    def do_help(self) -> None:
        """Método para mostrar la lista de funcionalidades ofrecidas por el
        intérprete."""
        help_txt = self._get_help_txt()

        print("El intérprete ofrece los siguientes métodos:\n")
        for line in help_txt:
            print(line)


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

    return parser.parse_args()


def get_user_input(opened_filename: str, opened_file_ext: str) -> list[str]:
    PS1 = (
        f"{MAGENTA_ESCAPE_START}(lang_shell){ESCAPE_END}"
        f" {BOLD_ESCAPE_START}{opened_filename}{opened_file_ext}{ESCAPE_END}"
        " > "
    )

    while True:
        raw_input = input(f"{PS1}")

        if raw_input == "" or raw_input.isspace():
            print("¡Introduzca un comando!")
        else:
            try:
                split_input = shlex.split(raw_input)
                return split_input
            except ValueError:
                print(
                    "No se tiene una cantidad correcta de comillas en la"
                    " entrada introducida."
                )


def get_method_parameters_and_types(func_sig: inspect.Signature) -> list[str]:
    param_list = []

    for key in func_sig.parameters.values():
        param_list.append(f"{key}")

    return param_list


def main() -> None:
    args = parse_cli_arguments()
    shell = ShellSession(args.file)

    try:
        while True:
            user_input = get_user_input(
                shell.opened_file.filename, shell.opened_file.file_extension
            )
            user_command = user_input[0]
            provided_args = user_input[1:]
            shell_method = getattr(shell, f"do_{user_command}", None)

            if shell_method is None:
                print(f"No se reconoce el comando '{user_command}'.")
            else:
                shell_method_sig = inspect.signature(shell_method)
                method_params = get_method_parameters_and_types(
                    shell_method_sig
                )

                try:
                    shell_method_sig.bind(*provided_args)
                except TypeError:
                    print(
                        "Se le ha pasado una cantidad de argumentos a"
                        f" '{user_command}' que es distinta de la cantidad"
                        " de argumentos que acepta."
                    )
                    print(
                        f"'{user_command}' espera recibir" f" {method_params}."
                    )
                    continue

                try:
                    shell_method(*provided_args)
                except TypeError as err:
                    print(
                        "Se encontró el siguiente error de tipo al ejecutar"
                        f" '{user_command}': {err}."
                    )
    except (KeyboardInterrupt, EOFError):
        print("\n")
        print("Ejecución del programa interrupida por teclado.")


if __name__ == "__main__":
    main()
