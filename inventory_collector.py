#!/usr/bin/env python3

#Coleta inventario de maquina Linux e gera saida em json + relatorio de ticket

import platform
import socket
import subprocess
import json
import psutil
from datetime import datetime

def run_cmd(cmd):
    """Executa coamndo e retorna saida limpa"""
    try:
        return subprocess.check_output(cmd, shell=True, text=True).strip()
    except subprocess.CalledProcessError:
        return ""

def get_hostname():
    return socket.gethostname()

def get_system_info():
    return {
            "os": run_cmd("grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '\"'"),
            "kernel": platform.release(),
            "architecture": platform.machine()
           }

def get_network_info():
    interfaces=[]
    for iface, addrs in psutil.net_if_addrs().items():
        ip = None
        mac = None
        for addr in addrs:
            if addr.family == socket.AF_INET:
                ip = addr.address
            elif addr.family == psutil.AF_LINK:
                mac = addr.address
        if ip or mac:
            interfaces.append({
                "name": iface,
                "ip_address": ip,
                "mac_address": mac
                })

    gateway = None
    try:
        route = run_cmd("ip route | grep default").split()
        if "via" in route:
            gateway = route[route.index("via") + 1]
    except Exception:
        pass

    dns_server = []
    try:
        with open("/etc/resolv.conf") as f:
            for line in f:
                if line.startwith("nameserver"):
                    dns_servers.append(line.split()[1])
    except Exception:
        pass

    return {
        "interfaces": interfaces,
        "gateway": gateway,
        "dns_servers": dns_server
    }

def get_disk_info():
    disk = psutil.disk_usage("/")
    return {
        "root_partition": {
            "total": f"{disk.total // (1024**3)}G",
            "used": f"{disk.used // (1024**3)}G",
            "free": f"{disk.free // (1024**3)}G"
        }
    }

def get_top_processes(n=5):
    processes = []
    for proc in sorted(psutil.process_iter(['pid','name','cpu_percent','memory_percent']),
                       key=lambda p: p.info['memory_percent'], reverse=True)[:n]:
        processes.append({
            "pid": proc.info['pid'],
            "name": proc.info['name'],
            "cpu_percent": proc.info['cpu_percent'],
            "mem_percent": round(proc.info['memory_percent'], 2)
        })
    return processes

def collect_inventory():
    return {
        "hostname": get_hostname(),
        "system": get_system_info(),
        "network": get_network_info(),
        "disk": get_disk_info(),
        "top_processes": get_top_processes()
    }

def save_outputs(inventory):
    # JSON completo
    with open("inventory.json", "w") as f:
        json.dump(inventory, f, indent=2)

    # Relatório em formato ticket
    with open("inventory_report.txt", "w") as f:
        f.write("===== INVENTÁRIO DE MÁQUINA =====\n")
        f.write(f"Data/Hora: {datetime.now()}\n\n")
        f.write(f"Hostname: {inventory['hostname']}\n")
        f.write(f"Sistema: {inventory['system']['os']}\n")
        f.write(f"Kernel: {inventory['system']['kernel']}\n")
        f.write(f"Arquitetura: {inventory['system']['architecture']}\n\n")

        f.write("=== Rede ===\n")
        f.write(f"Gateway: {inventory['network']['gateway']}\n")
        f.write(f"DNS: {', '.join(inventory['network']['dns_servers'])}\n")
        for iface in inventory['network']['interfaces']:
            f.write(f"Interface: {iface['name']} | IP: {iface['ip_address']} | MAC: {iface['mac_address']}\n")
        f.write("\n")

        f.write("=== Disco ===\n")
        f.write(f"Root: {inventory['disk']['root_partition']['total']} total | "
                f"{inventory['disk']['root_partition']['used']} usado | "
                f"{inventory['disk']['root_partition']['free']} livre\n\n")

        f.write("=== Top Processos ===\n")
        for proc in inventory['top_processes']:
            f.write(f"PID: {proc['pid']} | Nome: {proc['name']} | CPU: {proc['cpu_percent']}% | Mem: {proc['mem_percent']}%\n")

if __name__ == "__main__":
    inventory = collect_inventory()
    print(json.dumps(inventory, indent=2))  # mostra na tela
    save_outputs(inventory)                 # salva em arquivos
    print("\n✅ Arquivos gerados: inventory.json e inventory_report.txt")
