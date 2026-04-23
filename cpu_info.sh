#!/bin/bash
# ============================================================
# cpu_info.sh — Affiche les caractéristiques du processeur
# Usage : chmod +x cpu_info.sh && ./cpu_info.sh
# ============================================================

BOLD="\033[1m"
CYAN="\033[1;36m"
GREEN="\033[1;32m"
YELLOW="\033[1;33m"
RED="\033[1;31m"
RESET="\033[0m"

separator() {
    echo -e "${CYAN}──────────────────────────────────────────────────${RESET}"
}

header() {
    echo ""
    separator
    echo -e "${BOLD}  $1${RESET}"
    separator
}

# ── 1. Identification du CPU ────────────────────────────────
header "Processeur"

if [ -f /proc/cpuinfo ]; then
    MODEL=$(grep -m1 "model name" /proc/cpuinfo | cut -d: -f2 | xargs)
    VENDOR=$(grep -m1 "vendor_id" /proc/cpuinfo | cut -d: -f2 | xargs)
    FAMILY=$(grep -m1 "cpu family" /proc/cpuinfo | cut -d: -f2 | xargs)
    STEPPING=$(grep -m1 "stepping" /proc/cpuinfo | cut -d: -f2 | xargs)
    MICROCODE=$(grep -m1 "microcode" /proc/cpuinfo | cut -d: -f2 | xargs)

    echo -e "${GREEN}Modèle       :${RESET} $MODEL"
    echo -e "${GREEN}Fabricant     :${RESET} $VENDOR"
    echo -e "${GREEN}Famille CPU   :${RESET} $FAMILY"
    echo -e "${GREEN}Stepping      :${RESET} $STEPPING"
    echo -e "${GREEN}Microcode     :${RESET} $MICROCODE"
fi

# ── 2. Cœurs et Threads ────────────────────────────────────
header "Cœurs et Threads"

if command -v lscpu &>/dev/null; then
    CORES=$(lscpu | grep "^CPU(s):" | awk '{print $2}')
    CORES_PER_SOCKET=$(lscpu | grep "Core(s) per socket" | awk '{print $NF}')
    THREADS_PER_CORE=$(lscpu | grep "Thread(s) per core" | awk '{print $NF}')
    SOCKETS=$(lscpu | grep "Socket(s)" | awk '{print $NF}')

    echo -e "${GREEN}Sockets           :${RESET} $SOCKETS"
    echo -e "${GREEN}Cœurs par socket  :${RESET} $CORES_PER_SOCKET"
    echo -e "${GREEN}Threads par cœur  :${RESET} $THREADS_PER_CORE"
    echo -e "${GREEN}Total threads     :${RESET} $CORES"

    if [ "$THREADS_PER_CORE" -eq 2 ]; then
        echo -e "${GREEN}SMT / HT          :${RESET} Activé (×2)"
    else
        echo -e "${GREEN}SMT / HT          :${RESET} Désactivé ou non supporté"
    fi
else
    echo -e "${RED}lscpu non disponible.${RESET}"
fi

# ── 3. Fréquences ───────────────────────────────────────────
header "Fréquences"

if command -v lscpu &>/dev/null; then
    FREQ_MIN=$(lscpu | grep "CPU min MHz" | awk '{print $NF}')
    FREQ_MAX=$(lscpu | grep "CPU max MHz" | awk '{print $NF}')
    FREQ_CUR=$(grep -m1 "cpu MHz" /proc/cpuinfo | cut -d: -f2 | xargs)

    [ -n "$FREQ_CUR" ] && echo -e "${GREEN}Fréquence actuelle :${RESET} ${FREQ_CUR} MHz"
    [ -n "$FREQ_MIN" ] && echo -e "${GREEN}Fréquence min      :${RESET} ${FREQ_MIN} MHz"
    [ -n "$FREQ_MAX" ] && echo -e "${GREEN}Fréquence max      :${RESET} ${FREQ_MAX} MHz"
fi

# Fréquence par cœur
if [ -d /sys/devices/system/cpu/cpu0/cpufreq ]; then
    echo ""
    echo -e "${GREEN}Fréquence par cœur (MHz) :${RESET}"
    for cpu in /sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq; do
        if [ -f "$cpu" ]; then
            CORE_ID=$(echo "$cpu" | grep -oP 'cpu\K[0-9]+')
            FREQ=$(($(cat "$cpu") / 1000))
            echo "  Cœur $CORE_ID : ${FREQ} MHz"
        fi
    done
fi

# ── 4. Cache ────────────────────────────────────────────────
header "Cache"

if command -v lscpu &>/dev/null; then
    lscpu | grep -iE "^L[123]" | while read -r line; do
        echo -e "${GREEN}$line${RESET}"
    done
fi

# Détail via sysfs
if [ -d /sys/devices/system/cpu/cpu0/cache ]; then
    echo ""
    echo -e "${GREEN}Détail par niveau :${RESET}"
    for idx in /sys/devices/system/cpu/cpu0/cache/index*; do
        if [ -d "$idx" ]; then
            LEVEL=$(cat "$idx/level" 2>/dev/null)
            TYPE=$(cat "$idx/type" 2>/dev/null)
            SIZE=$(cat "$idx/size" 2>/dev/null)
            WAYS=$(cat "$idx/ways_of_associativity" 2>/dev/null)
            SETS=$(cat "$idx/number_of_sets" 2>/dev/null)
            echo "  L${LEVEL} ${TYPE} : ${SIZE} (${WAYS}-way, ${SETS} sets)"
        fi
    done
fi

# ── 5. Architecture et jeu d'instructions ───────────────────
header "Architecture et jeu d'instructions"

if command -v lscpu &>/dev/null; then
    ARCH=$(lscpu | grep "^Architecture" | awk '{print $2}')
    BYTE_ORDER=$(lscpu | grep "Byte Order" | cut -d: -f2 | xargs)
    echo -e "${GREEN}Architecture  :${RESET} $ARCH"
    echo -e "${GREEN}Byte Order    :${RESET} $BYTE_ORDER"
fi

# Flags importants
if [ -f /proc/cpuinfo ]; then
    FLAGS=$(grep -m1 "^flags" /proc/cpuinfo | cut -d: -f2)

    echo ""
    echo -e "${GREEN}Extensions détectées :${RESET}"

    check_flag() {
        if echo "$FLAGS" | grep -qw "$1"; then
            echo -e "  ✓ $2"
        else
            echo -e "  ✗ $2 ${YELLOW}(absent)${RESET}"
        fi
    }

    check_flag "sse4_2"   "SSE 4.2"
    check_flag "avx"      "AVX"
    check_flag "avx2"     "AVX2"
    check_flag "avx512f"  "AVX-512"
    check_flag "aes"      "AES-NI (chiffrement matériel)"
    check_flag "sha_ni"   "SHA-NI (hash matériel)"
    check_flag "svm"      "AMD-V / SVM (virtualisation)"
    check_flag "vmx"      "Intel VT-x (virtualisation)"
    check_flag "sev"      "AMD SEV (chiffrement mémoire VM)"
    check_flag "sgx"      "Intel SGX (enclaves sécurisées)"
    check_flag "rdrand"   "RDRAND (génération aléatoire matérielle)"
    check_flag "nx"       "NX / XD (protection exécution)"
    check_flag "smep"     "SMEP (protection noyau)"
    check_flag "smap"     "SMAP (protection noyau)"
    check_flag "pti"      "PTI / KPTI (mitigation Meltdown)"
    check_flag "ibrs"     "IBRS (mitigation Spectre)"
    check_flag "ssbd"     "SSBD (mitigation Spectre v4)"
fi

# ── 6. Virtualisation ──────────────────────────────────────
header "Virtualisation"

if command -v lscpu &>/dev/null; then
    VIRT=$(lscpu | grep "Virtualization" | cut -d: -f2 | xargs)
    if [ -n "$VIRT" ]; then
        echo -e "${GREEN}Support :${RESET} $VIRT"
    else
        echo -e "${YELLOW}Non détecté ou désactivé dans le BIOS.${RESET}"
    fi
fi

# Vérif VT-x / AMD-V actif dans le kernel
if [ -f /dev/kvm ]; then
    echo -e "${GREEN}KVM         :${RESET} Disponible (/dev/kvm présent)"
else
    echo -e "${YELLOW}KVM         :${RESET} Non disponible (vérifier BIOS ou module kvm)"
fi

# ── 7. Température ──────────────────────────────────────────
header "Température"

if command -v sensors &>/dev/null; then
    sensors 2>/dev/null | grep -iEA2 "k10temp|coretemp|cpu|tctl|tdie" | head -15
else
    echo -e "${YELLOW}sensors non disponible. Installe lm-sensors (apt install lm-sensors && sudo sensors-detect).${RESET}"
    # Fallback sysfs
    for f in /sys/class/hwmon/hwmon*/temp*_input; do
        if [ -f "$f" ]; then
            LABEL_FILE="${f%_input}_label"
            if [ -f "$LABEL_FILE" ]; then
                LABEL=$(cat "$LABEL_FILE")
            else
                LABEL=$(basename "$f")
            fi
            TEMP=$(($(cat "$f") / 1000))
            echo "  $LABEL : ${TEMP}°C"
        fi
    done
fi

# ── 8. TDP / Consommation ──────────────────────────────────
header "Consommation énergétique"

# Via RAPL (Running Average Power Limit)
RAPL_DIR="/sys/class/powercap"
if [ -d "$RAPL_DIR" ]; then
    for zone in "$RAPL_DIR"/intel-rapl:* "$RAPL_DIR"/amd-rapl:*; do
        if [ -d "$zone" ] && [ -f "$zone/name" ] && [ -f "$zone/energy_uj" ]; then
            NAME=$(cat "$zone/name" 2>/dev/null)
            if [ -f "$zone/constraint_0_power_limit_uw" ]; then
                LIMIT=$(($(cat "$zone/constraint_0_power_limit_uw" 2>/dev/null) / 1000000))
                echo -e "${GREEN}$NAME — Power Limit :${RESET} ${LIMIT} W"
            fi
        fi
    done
    echo -e "${YELLOW}Note : pour la conso temps réel, lance 'sudo turbostat --interval 2'.${RESET}"
else
    echo -e "${YELLOW}RAPL non disponible.${RESET}"
fi

# ── 9. Gouverneur CPU ──────────────────────────────────────
header "Gouverneur de fréquence"

if [ -f /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor ]; then
    GOV=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)
    AVAIL=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors 2>/dev/null)
    echo -e "${GREEN}Actuel      :${RESET} $GOV"
    echo -e "${GREEN}Disponibles :${RESET} $AVAIL"
else
    echo -e "${YELLOW}Informations cpufreq non disponibles.${RESET}"
fi

# ── 10. Résumé lscpu ───────────────────────────────────────
header "Résumé complet (lscpu)"

if command -v lscpu &>/dev/null; then
    lscpu
fi

echo ""
separator
echo -e "${BOLD}  Scan CPU terminé.${RESET}"
separator
echo ""
