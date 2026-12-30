# TODO
# 1. Modificar get_user_input() para lidiar con inputs que son espacios en
#    blanco, o que les falta comillas.
# 3. Añadir un comando "help" para mostrar una lista de métodos disponibles.
# 4. Registrar una lista válida de variables de entorno en _lang_core, para
#    que el método "set" avise sobre variables que no existen y no quiera
#    setear cosas incorrectas.
#    2.1. Esa lista se podría mostrar en un método "env" que diga cuales son
#         las variables de entorno que se pueden setear.
# 5. Añadir la posibilidad de recordar comandos introducidos anteriormente.
# 6. Reemplazar usos de sys.exit(1) (y un CalledProcessError en execute() de
#    AbstractBackend sin controlar) con excepciones, para que cada programa
#    pueda lidiar con ellas como resulte más conveniente.

import argparse
import inspect
import os
import shlex
import subprocess
import sys

from _lang_core import get_backend_object, show_info


class ShellSession:
    def __init__(self, file_name: str) -> None:
        self.opened_file = get_backend_object(
            source_file_name=file_name, debug_build_required=False
        )

    def do_info(self) -> None:
        show_info(self.opened_file)

    def do_compile(self) -> None:
        self.do_info()
        self.opened_file.compile()

    def do_execute(self) -> None:
        self.do_info()
        self.opened_file.execute()

    def do_remove(self) -> None:
        self.opened_file.remove_compiled_files()

    def do_debug(self) -> None:
        self.opened_file.debug_build = not self.opened_file.debug_build
        print(
            f"Estado de depuración cambiado a: {self.opened_file.debug_build}"
        )

    def do_set(self, env_var: str, env_value: str) -> None:
        os.environ[f"{env_var}"] = env_value
        # Para asegurarme de que el valor cambió,
        # lo obtengo del sistema, en vez de utilizar
        # el provisto por el usuario.
        new_env_value = os.getenv(env_var)
        print(f"Nuevo valor de '{env_var}': {new_env_value}")

    def do_open(self, file_name: str) -> None:
        self.__init__(file_name)

    def do_exit(self) -> None:
        sys.exit(0)

    def do_clear(self) -> None:
        command = "cls" if os.name == "nt" else "clear"
        subprocess.run([command])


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
    MAGENTA_ESCAPE_START = "\x1b[1;95m"
    BOLD_ESCAPE_START = "\x1b[1;37m"
    ESCAPE_END = "\x1b[0m"
    PS1 = (
        f"{MAGENTA_ESCAPE_START}(lang_shell){ESCAPE_END}"
        f" {BOLD_ESCAPE_START}{opened_filename}{opened_file_ext}{ESCAPE_END}"
        " > "
    )

    while True:
        raw_input = input(f"{PS1}")

        if raw_input == "":
            print("¡Introduzca un comando!")
        else:
            split_input = shlex.split(raw_input)
            return split_input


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
                        f"'{user_command}' espera recibir"
                        f" {method_params}."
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
