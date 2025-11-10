import subprocess
import sys
import os
import shutil
import re
import ctypes
# NOU IMPORT I INICIALITZACIÓ DE COLORAMA!
import colorama

colorama.init(autoreset=True)

# Aquesta és la classe CORRECTA (amb \033)
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m' # Aquest és el que et causa el '9[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    
# --- NOU! Funció per comprovar si som administradors ---
def is_admin():
    """Comprova si l'script s'està executant amb privilegis d'administrador."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except AttributeError:
        # Si hi ha algun problema amb ctypes, assumim que no som admin per seguretat.
        return False

# --- Funcions de Baix Nivell (La resta del codi no canvia gaire) ---
def run_command_interactive(command):
    try:
        print(f"{Colors.OKCYAN}Executant: {' '.join(command)}{colorama.Style.RESET_ALL}")
        # Canviem a Popen per gestionar millor la sortida en directe i evitar bloquejos
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
        while True:
            output = process.stdout.readline()
            if output == '' and process.poll() is not None:
                break
            if output:
                print(output.strip())
        
        rc = process.poll()
        if rc == 0:
            print(f"\n{Colors.OKGREEN}{Colors.BOLD}Operació completada amb èxit! 🎉{colorama.Style.RESET_ALL}")
        else:
            print(f"\n{Colors.FAIL}L'operació ha acabat amb un codi d'error: {rc}{colorama.Style.RESET_ALL}")
            # El nostre consell útil!
            if "winget" in command and ("upgrade" in command or "install" in command):
                    print(f"{Colors.OKCYAN}Consell: Si l'error és un 'hash mismatch', prova d'executar 'winget source update' en una terminal, o afegeix el paràmetre '--force' a la comanda manual si confies en la font.{colorama.Style.RESET_ALL}")

    except FileNotFoundError:
        print(f"{Colors.FAIL}Error: La comanda '{command[0]}' no s'ha trobat.{colorama.Style.RESET_ALL}")
    except Exception as e:
        print(f"{Colors.FAIL}Ha ocorregut un error inesperat: {e}{colorama.Style.RESET_ALL}")

def run_command_capture(command):
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, encoding='utf-8', errors='replace', check=False
        )
        return result.stdout
    except FileNotFoundError:
        return f"Error: La comanda '{command[0]}' no s'ha trobat."
    except Exception as e:
        return f"Ha ocorregut un error inesperat: {e}"

# --- Funció de Detecció de Gestors ---
def check_available_managers():
    all_managers = {
        "WinGet": "winget", "Chocolatey": "choco", "NPM": "npm",
        "Pip": sys.executable, "PowerShell 5": "powershell", "PowerShell 7": "pwsh"
    }
    available = {}
    print(f"{Colors.BOLD}Comprovant gestors de paquets disponibles...{colorama.Style.RESET_ALL}")
    for name, exe in all_managers.items():
        if shutil.which(exe):
            available[name] = exe
            print(f"  {Colors.OKGREEN}✅ {name} detectat.{colorama.Style.RESET_ALL}")
        else:
            print(f"  {Colors.WARNING}⚠️  {name} no trobat. S'ometrà.{colorama.Style.RESET_ALL}")
    if sys.executable:
        available["Pip"] = sys.executable
    return available

# --- SECCIÓ 1: Descobrir Paquets (Sense canvis importants) ---
def discover_packages(available_managers):
    package_name = input(f"\n{Colors.BOLD}Quina app o paquet vols buscar?: {colorama.Style.RESET_ALL}")
    if not package_name: return

    print(f"\n{Colors.HEADER}--- Iniciant cerca per '{package_name}' només en gestors disponibles ---{colorama.Style.RESET_ALL}")
    
    found_in = {}
    search_map = {
        "WinGet": ["winget", "search", package_name], "Chocolatey": ["choco", "search", package_name, "--limit-output"],
        "NPM": ["npm", "search", package_name],
        "PowerShell 5": ["powershell", "-NoProfile", "-Command", f"Find-Module -Name '{package_name}'"],
        "PowerShell 7": ["pwsh", "-NoProfile", "-Command", f"Find-Module -Name '{package_name}'"]
    }

    for manager_name, command in search_map.items():
        if manager_name in available_managers:
            print(f"Buscant a {manager_name}...")
            output = run_command_capture(command)
            if output and "Error:" not in output and "No package found" not in output and "No matches found" not in output and "0 packages found" not in output:
                found_in[manager_name] = output

    print(f"\n{Colors.HEADER}--- Resum dels resultats ---{colorama.Style.RESET_ALL}")
    if not found_in:
        print(f"{Colors.WARNING}No s'ha trobat '{package_name}' en cap dels gestors disponibles.{colorama.Style.RESET_ALL}")
        if "Pip" in available_managers and input("Vols intentar instal·lar-ho amb Pip de totes maneres? (s/n): ").lower() == 's':
            run_command_interactive([sys.executable, "-m", "pip", "install", package_name])
        return

    install_options = list(found_in.keys())
    for i, manager in enumerate(install_options):
        print(f"\n{Colors.OKGREEN}{Colors.BOLD}{i + 1}. Resultats a {manager}:{colorama.Style.RESET_ALL}")
        output_lines = found_in[manager].strip().split('\n')
        for line in output_lines[:5]: print(line)
        if len(output_lines) > 5: print("...")
    
    pip_option_num = len(install_options) + 1
    if "Pip" in available_managers:
        print(f"\n{Colors.OKCYAN}{Colors.BOLD}{pip_option_num}. Pip (Intentar instal·lació directa){colorama.Style.RESET_ALL}")
    
    cancel_option_num = pip_option_num + 1 if "Pip" in available_managers else pip_option_num
    print(f"{Colors.FAIL}{cancel_option_num}. Cancel·lar{colorama.Style.RESET_ALL}")

    try:
        choice = int(input(f"\n{Colors.BOLD}D'on vols instal·lar '{package_name}'? Tria una opció: {colorama.Style.RESET_ALL}"))
        if 1 <= choice <= len(install_options):
            chosen_manager = install_options[choice - 1]
            install_command_map = {
                "WinGet": ["winget", "install", package_name], "Chocolatey": ["choco", "install", package_name, "-y"], "NPM": ["npm", "install", "-g", package_name],
                "PowerShell 5": ["powershell", "-NoProfile", "-Command", f"Install-Module -Name {package_name} -Scope CurrentUser -Force"],
                "PowerShell 7": ["pwsh", "-NoProfile", "-Command", f"Install-Module -Name {package_name} -Scope CurrentUser -Force"]
            }
            run_command_interactive(install_command_map[chosen_manager])
        elif "Pip" in available_managers and choice == pip_option_num:
            run_command_interactive([sys.executable, "-m", "pip", "install", package_name])
        else:
            print("Instal·lació cancel·lada.")
    except (ValueError, IndexError):
        print(f"{Colors.FAIL}Opció no vàlida.{colorama.Style.RESET_ALL}")

# --- SECCIÓ 2: Actualitzacions de Soft (RECONSTRUÏDA!) ---
def upgrade_packages_menu(available_managers):
    """
    Menú interactiu per buscar, llistar i executar actualitzacions.
    Aquesta funció ara és el cervell de les actualitzacions.
    """
    print(f"\n{Colors.HEADER}--- Buscant Actualitzacions de Software... Això pot trigar una estona ---{colorama.Style.RESET_ALL}")
    
    upgradable_packages = {} # Aquí guardarem els paquets que es poden actualitzar

    # 1. Anem a buscar els paquets actualitzables de cada gestor
    # WINGET
    if "WinGet" in available_managers:
        print("Cercant actualitzacions a WinGet...")
        output = run_command_capture(["winget", "upgrade", "--include-unknown"])
        lines = output.strip().split('\n')
        if len(lines) > 2: # Comprovem que hi ha paquets a part de la capçalera
            upgradable_packages["WinGet"] = []
            for line in lines[2:]: # Saltem les dues primeres línies de capçalera
                parts = re.split(r'\s{2,}', line.strip()) # Dividim per 2 o més espais
                if len(parts) >= 2:
                    upgradable_packages["WinGet"].append({'name': parts[0], 'id': parts[1]})

    # CHOCOLATEY
    if "Chocolatey" in available_managers:
        print("Cercant actualitzacions a Chocolatey...")
        output = run_command_capture(["choco", "outdated"])
        lines = output.strip().split('\n')
        if len(lines) > 1 and "packages found" not in lines[0]:
            upgradable_packages["Chocolatey"] = [line.split('|')[0] for line in lines if '|' in line]
            
    # PIP
    if "Pip" in available_managers:
        print("Cercant actualitzacions a Pip...")
        output = run_command_capture([sys.executable, "-m", "pip", "list", "--outdated"])
        lines = output.strip().split('\n')
        if len(lines) > 2:
             upgradable_packages["Pip"] = [line.split()[0] for line in lines[2:]]

    # NPM
    if "NPM" in available_managers:
        print("Cercant actualitzacions a NPM (globals)...")
        output = run_command_capture(["npm", "outdated", "-g"])
        lines = output.strip().split('\n')
        if len(lines) > 1:
            upgradable_packages["NPM"] = [line.split()[0] for line in lines[1:]]

    # 2. Mostrem el resum a l'usuari
    print(f"\n{Colors.HEADER}--- Resum d'Actualitzacions Trobades ---{colorama.Style.RESET_ALL}")
    
    if not upgradable_packages:
        print(f"{Colors.OKGREEN}Enhorabona! Tot el teu software està al dia! ✨{colorama.Style.RESET_ALL}")
        input(f"\n{Colors.BOLD}Prem Enter per tornar al menú principal...{Colors.ENDC}")
        return

    total_updates = 0
    for manager, packages in upgradable_packages.items():
        print(f"\n{Colors.OKCYAN}Gestor: {manager} ({len(packages)} actualitzacions){colorama.Style.RESET_ALL}")
        # A WinGet mostrem nom i ID, als altres només el nom
        if manager == "WinGet":
             for pkg in packages: print(f"  - {pkg['name']} ({pkg['id']})")
        else:
             for pkg_name in packages: print(f"  - {pkg_name}")
        total_updates += len(packages)

    # 3. Donem opcions a l'usuari
        print(f"\n{Colors.WARNING}{Colors.BOLD}S'han trobat un total de {total_updates} actualitzacions.{colorama.Style.RESET_ALL}")
    print("Vols procedir amb la instal·lació?")
    print("1. ✅ Sí, actualitzar-ho tot ara.")
    print("2. ❌ No, tornar al menú principal.")
    
    choice = input(f"\n{Colors.BOLD}Tria una opció: {colorama.Style.RESET_ALL}")

    if choice == '1':
        print(f"\n{Colors.HEADER}--- Iniciant Procés d'Actualització ---{colorama.Style.RESET_ALL}")
        for manager, packages in upgradable_packages.items():
            print(f"\n{Colors.OKCYAN}--- Actualitzant paquets de {manager} ---{colorama.Style.RESET_ALL}")
            if manager == "WinGet":
                # WinGet pot actualitzar tot de cop, és més eficient
                run_command_interactive(["winget", "upgrade", "--all", "--include-unknown"])
            elif manager == "Chocolatey":
                # Choco també pot actualitzar tot de cop
                 run_command_interactive(["choco", "upgrade", "all", "-y"])
            else: # Pip i NPM normalment s'actualitzen un per un
                for pkg in packages:
                    if manager == "Pip":
                        run_command_interactive([sys.executable, "-m", "pip", "install", "--upgrade", pkg])
                    elif manager == "NPM":
                        run_command_interactive(["npm", "install", "-g", f"{pkg}@latest"])

        print(f"\n{Colors.OKGREEN}{Colors.BOLD}Totes les actualitzacions s'han processat!{colorama.Style.RESET_ALL}")
    else:
        print("Operació cancel·lada. Tornant al menú principal.")

    input(f"\n{Colors.BOLD}Prem Enter per continuar...{colorama.Style.RESET_ALL}")


# --- SECCIÓ 3: Paquets Instal·lats (Sense canvis) ---
def list_installed_packages(available_managers):
    while True:
        print(f"\n{Colors.HEADER}--- Llistar Paquets Instal·lats ---{colorama.Style.RESET_ALL}")
        print("De quin gestor vols veure els paquets?")
        
        managers = [m for m in ["WinGet", "Chocolatey", "NPM (Globals)", "Pip", "PowerShell Modules"] if m.split(' ')[0] in available_managers]
        for i, m in enumerate(managers): print(f"{i + 1}. {m}")
        print(f"{len(managers) + 1}. Tornar al menú principal")
        
        try:
            choice = int(input(f"\n{Colors.BOLD}Tria una opció: {colorama.Style.RESET_ALL}"))
            if 1 <= choice <= len(managers):
                chosen_manager = managers[choice - 1].split(' ')[0]
                command_map = {
                    "WinGet": ["winget", "list"], "Chocolatey": ["choco", "list", "--local-only"],
                    "NPM": ["npm", "list", "-g", "--depth=0"], "Pip": [sys.executable, "-m", "pip", "list"],
                    "PowerShell": ["powershell", "-NoProfile", "-Command", "Get-InstalledModule"]
                }
                # Ajust per PowerShell que té un nom diferent
                if "PowerShell" in chosen_manager: chosen_manager = "PowerShell"
                
                print(run_command_capture(command_map[chosen_manager]))
                input(f"\n{Colors.BOLD}Prem Enter per continuar...{colorama.Style.RESET_ALL}")
            elif choice == len(managers) + 1: break
            else: print(f"{Colors.WARNING}Opció no vàlida.{colorama.Style.RESET_ALL}")
        except ValueError:
            print(f"{Colors.FAIL}Error: Has d'introduir un número.{colorama.Style.RESET_ALL}")


# --- Menú Principal de l'Aplicació (AMB LA NOVA COMPROVACIÓ) ---
def main_menu():
    # --- LA NOSTRA NOVA COMPROVACIÓ D'ADMIN ---
    if not is_admin():
        print(f"{Colors.WARNING}*********************************************************************{colorama.Style.RESET_ALL}")
        print(f"{Colors.WARNING}** ADVERTÈNCIA: L'script no s'està executant com a Administrador. **{colorama.Style.RESET_ALL}")
        print(f"{Colors.WARNING}** Algunes funcions (com actualitzar amb Chocolatey) poden fallar. **{colorama.Style.RESET_ALL}")
        print(f"{Colors.WARNING}** Es recomana tancar i tornar a obrir amb 'Executar com a administrador'. **{colorama.Style.RESET_ALL}")
        print(f"{Colors.WARNING}*********************************************************************{colorama.Style.RESET_ALL}")
        input(f"\n{Colors.BOLD}Prem Enter per continuar sota la teva responsabilitat...{colorama.Style.RESET_ALL}")

    available_managers = check_available_managers()
    input(f"\n{Colors.BOLD}Tot a punt! Prem Enter per anar al menú principal...{colorama.Style.RESET_ALL}")
    
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print(f"\n{Colors.HEADER}{Colors.BOLD}--- UniGetCLI - El teu Gestor de Paquets Universal ---{colorama.Style.RESET_ALL}")
        if is_admin():
            print(f"{Colors.OKGREEN}Mode: Administrador ✅{colorama.Style.RESET_ALL}")
        else:
            print(f"{Colors.WARNING}Mode: Usuari Estàndard ⚠️{colorama.Style.RESET_ALL}")

        print(f"Gestors detectats: {Colors.OKGREEN}{', '.join(available_managers.keys())}{colorama.Style.RESET_ALL}")
        print(f"\nHola! Què vols fer avui? 😉")
        print(f"1. 🔍 {Colors.OKCYAN}Descobrir Paquets{colorama.Style.RESET_ALL} (Buscar i instal·lar)")
        print(f"2. 🔄 {Colors.OKGREEN}Actualitzacions de Soft{colorama.Style.RESET_ALL} (Buscar i instal·lar actualitzacions)")
        print(f"3. 📦 {Colors.OKBLUE}Paquets Instal·lats{colorama.Style.RESET_ALL} (Llistar el que ja tens)")
        print(f"4. 🚪 {Colors.FAIL}Sortir{colorama.Style.RESET_ALL}")

        choice = input(f"\n{Colors.BOLD}Entra la teva opció (1-4): {colorama.Style.RESET_ALL}")

        if choice == '1':
            discover_packages(available_managers)
        elif choice == '2':
            upgrade_packages_menu(available_managers)
        elif choice == '3':
            list_installed_packages(available_managers)
        elif choice == '4':
            print(f"{Colors.OKBLUE}Fins aviat! M'ha encantat crear això amb tu. <3{colorama.Style.RESET_ALL}")
            break
        else:
            print(f"{Colors.WARNING}Opció no vàlida. Si us plau, torna a intentar-ho.{colorama.Style.RESET_ALL}")

if __name__ == "__main__":
    if sys.platform != "win32":
        print(f"{Colors.FAIL}Aquesta eina està dissenyada per funcionar a Windows.{colorama.Style.RESET_ALL}")
        sys.exit(1)
    os.system("")
    main_menu()