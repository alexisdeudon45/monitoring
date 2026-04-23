#!/bin/bash
# ============================================================
# gpu_info.sh — Affiche les caractéristiques de la carte graphique
# Compatible : NVIDIA, AMD, Intel (iGPU et dédié)
# Usage : chmod +x gpu_info.sh && ./gpu_info.sh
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

# ── 1. Détection des GPU via lspci ──────────────────────────
header "GPU détecté(s) (lspci)"

if command -v lspci &>/dev/null; then
    GPU_LIST=$(lspci | grep -iE "vga|3d|display")
    if [ -n "$GPU_LIST" ]; then
        echo "$GPU_LIST"
    else
        echo -e "${YELLOW}Aucun GPU détecté via lspci.${RESET}"
    fi
else
    echo -e "${RED}lspci non disponible. Installe pciutils (apt install pciutils).${RESET}"
fi

# ── 2. Driver et module noyau ───────────────────────────────
header "Driver / Module noyau"

if command -v lspci &>/dev/null; then
    lspci -k | grep -iEA3 "vga|3d|display" | grep -iE "driver|module" | sort -u
else
    echo -e "${YELLOW}lspci indisponible.${RESET}"
fi

# ── 3. Infos détaillées via /sys et glxinfo ─────────────────
header "Informations OpenGL / Mesa"

if command -v glxinfo &>/dev/null; then
    glxinfo | grep -iE "opengl renderer|opengl version|opengl vendor|device" | head -5
else
    echo -e "${YELLOW}glxinfo non disponible. Installe mesa-utils (apt install mesa-utils).${RESET}"
fi

# ── 4. NVIDIA (nvidia-smi) ──────────────────────────────────
if command -v nvidia-smi &>/dev/null; then
    header "NVIDIA — nvidia-smi"

    echo -e "${GREEN}Résumé :${RESET}"
    nvidia-smi --query-gpu=name,driver_version,pci.bus_id --format=csv,noheader 2>/dev/null

    echo ""
    echo -e "${GREEN}Mémoire (VRAM) :${RESET}"
    nvidia-smi --query-gpu=memory.total,memory.used,memory.free --format=csv,noheader 2>/dev/null

    echo ""
    echo -e "${GREEN}Fréquences :${RESET}"
    nvidia-smi --query-gpu=clocks.gr,clocks.max.gr,clocks.mem,clocks.max.mem --format=csv,noheader 2>/dev/null

    echo ""
    echo -e "${GREEN}Température & consommation :${RESET}"
    nvidia-smi --query-gpu=temperature.gpu,power.draw,power.limit --format=csv,noheader 2>/dev/null

    echo ""
    echo -e "${GREEN}Utilisation :${RESET}"
    nvidia-smi --query-gpu=utilization.gpu,utilization.memory --format=csv,noheader 2>/dev/null

    echo ""
    echo -e "${GREEN}Architecture / CUDA :${RESET}"
    nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null
    echo -n "CUDA cores : "
    # Pas dispo nativement via nvidia-smi, on tente via deviceQuery si présent
    if command -v deviceQuery &>/dev/null; then
        deviceQuery | grep "CUDA Cores" | head -1
    else
        echo "N/A (installe cuda-samples pour deviceQuery)"
    fi
fi

# ── 5. AMD (via /sys et radeontop) ─────────────────────────
if lspci 2>/dev/null | grep -iq "amd\|radeon\|ati"; then
    header "AMD — Infos système"

    # VRAM
    for f in /sys/class/drm/card*/device/mem_info_vram_total; do
        if [ -f "$f" ]; then
            VRAM_BYTES=$(cat "$f")
            VRAM_MB=$((VRAM_BYTES / 1024 / 1024))
            echo "VRAM totale : ${VRAM_MB} Mo"
        fi
    done

    for f in /sys/class/drm/card*/device/mem_info_vram_used; do
        if [ -f "$f" ]; then
            USED_BYTES=$(cat "$f")
            USED_MB=$((USED_BYTES / 1024 / 1024))
            echo "VRAM utilisée : ${USED_MB} Mo"
        fi
    done

    # Fréquences
    for f in /sys/class/drm/card*/device/pp_dpm_sclk; do
        if [ -f "$f" ]; then
            echo ""
            echo -e "${GREEN}Fréquences GPU disponibles :${RESET}"
            cat "$f"
        fi
    done

    for f in /sys/class/drm/card*/device/pp_dpm_mclk; do
        if [ -f "$f" ]; then
            echo ""
            echo -e "${GREEN}Fréquences mémoire disponibles :${RESET}"
            cat "$f"
        fi
    done

    # Température via hwmon
    for f in /sys/class/drm/card*/device/hwmon/hwmon*/temp1_input; do
        if [ -f "$f" ]; then
            TEMP=$(($(cat "$f") / 1000))
            echo ""
            echo "Température GPU : ${TEMP}°C"
        fi
    done

    if command -v radeontop &>/dev/null; then
        echo ""
        echo -e "${YELLOW}Tip : lance 'radeontop' pour le monitoring en temps réel.${RESET}"
    fi
fi

# ── 6. Intel iGPU ───────────────────────────────────────────
if lspci 2>/dev/null | grep -iq "intel.*vga\|intel.*graphics\|intel.*display"; then
    header "Intel iGPU"

    if command -v intel_gpu_top &>/dev/null; then
        echo -e "${YELLOW}Tip : lance 'sudo intel_gpu_top' pour le monitoring en temps réel.${RESET}"
    fi

    # Fréquences via sysfs
    for f in /sys/class/drm/card*/gt_max_freq_mhz; do
        if [ -f "$f" ]; then
            echo "Fréquence max GPU : $(cat "$f") MHz"
        fi
    done
    for f in /sys/class/drm/card*/gt_cur_freq_mhz; do
        if [ -f "$f" ]; then
            echo "Fréquence actuelle GPU : $(cat "$f") MHz"
        fi
    done
fi

# ── 7. Vulkan ───────────────────────────────────────────────
header "Support Vulkan"

if command -v vulkaninfo &>/dev/null; then
    vulkaninfo --summary 2>/dev/null | grep -iE "gpu|driver|api|device" | head -10
else
    echo -e "${YELLOW}vulkaninfo non disponible. Installe vulkan-tools (apt install vulkan-tools).${RESET}"
fi

# ── 8. Résumé rapide via lshw ───────────────────────────────
header "Résumé (lshw)"

if command -v lshw &>/dev/null; then
    sudo lshw -C display 2>/dev/null | grep -iE "product|vendor|driver|clock|width|memory" | sed 's/^/  /'
else
    echo -e "${YELLOW}lshw non disponible. Installe-le (apt install lshw).${RESET}"
fi

echo ""
separator
echo -e "${BOLD}  Scan terminé.${RESET}"
separator
echo ""
