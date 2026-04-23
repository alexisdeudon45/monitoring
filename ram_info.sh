#!/bin/bash
# ============================================================
# ram_info.sh — Affiche les caractéristiques de la RAM
# Usage : chmod +x ram_info.sh && ./ram_info.sh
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

# ── 1. Capacité totale et utilisation ───────────────────────
header "Capacité et utilisation"

if [ -f /proc/meminfo ]; then
    TOTAL_KB=$(grep "^MemTotal" /proc/meminfo | awk '{print $2}')
    AVAIL_KB=$(grep "^MemAvailable" /proc/meminfo | awk '{print $2}')
    FREE_KB=$(grep "^MemFree" /proc/meminfo | awk '{print $2}')
    BUFFERS_KB=$(grep "^Buffers" /proc/meminfo | awk '{print $2}')
    CACHED_KB=$(grep "^Cached" /proc/meminfo | awk '{print $2}')
    SWAP_TOTAL_KB=$(grep "^SwapTotal" /proc/meminfo | awk '{print $2}')
    SWAP_FREE_KB=$(grep "^SwapFree" /proc/meminfo | awk '{print $2}')

    TOTAL_MB=$((TOTAL_KB / 1024))
    AVAIL_MB=$((AVAIL_KB / 1024))
    USED_MB=$(( (TOTAL_KB - AVAIL_KB) / 1024 ))
    FREE_MB=$((FREE_KB / 1024))
    BUFFERS_MB=$((BUFFERS_KB / 1024))
    CACHED_MB=$((CACHED_KB / 1024))
    SWAP_TOTAL_MB=$((SWAP_TOTAL_KB / 1024))
    SWAP_USED_MB=$(( (SWAP_TOTAL_KB - SWAP_FREE_KB) / 1024 ))

    TOTAL_GB=$(awk "BEGIN {printf \"%.1f\", $TOTAL_KB / 1048576}")
    AVAIL_GB=$(awk "BEGIN {printf \"%.1f\", $AVAIL_KB / 1048576}")
    USED_GB=$(awk "BEGIN {printf \"%.1f\", ($TOTAL_KB - $AVAIL_KB) / 1048576}")

    USAGE_PCT=$(awk "BEGIN {printf \"%.1f\", ($TOTAL_KB - $AVAIL_KB) / $TOTAL_KB * 100}")

    echo -e "${GREEN}RAM totale       :${RESET} ${TOTAL_MB} Mo (${TOTAL_GB} Go)"
    echo -e "${GREEN}RAM utilisée     :${RESET} ${USED_MB} Mo (${USED_GB} Go) — ${USAGE_PCT}%"
    echo -e "${GREEN}RAM disponible   :${RESET} ${AVAIL_MB} Mo (${AVAIL_GB} Go)"
    echo -e "${GREEN}RAM libre (pure) :${RESET} ${FREE_MB} Mo"
    echo -e "${GREEN}Buffers          :${RESET} ${BUFFERS_MB} Mo"
    echo -e "${GREEN}Cache            :${RESET} ${CACHED_MB} Mo"
    echo ""
    echo -e "${GREEN}Swap total       :${RESET} ${SWAP_TOTAL_MB} Mo"
    echo -e "${GREEN}Swap utilisé     :${RESET} ${SWAP_USED_MB} Mo"

    # Barre visuelle
    BAR_WIDTH=40
    FILLED=$(awk "BEGIN {printf \"%d\", $USAGE_PCT / 100 * $BAR_WIDTH}")
    EMPTY=$((BAR_WIDTH - FILLED))
    BAR=$(printf "%${FILLED}s" | tr ' ' '█')$(printf "%${EMPTY}s" | tr ' ' '░')
    echo ""
    echo -e "${GREEN}Utilisation :${RESET} [${BAR}] ${USAGE_PCT}%"
fi

# ── 2. Détail par barrette (dmidecode) ──────────────────────
header "Barrettes installées (dmidecode)"

if command -v dmidecode &>/dev/null; then
    DIMM_INFO=$(sudo dmidecode -t memory 2>/dev/null)

    if [ -n "$DIMM_INFO" ]; then
        # Nombre de slots
        TOTAL_SLOTS=$(echo "$DIMM_INFO" | grep -c "Memory Device" 2>/dev/null)
        POPULATED=$(echo "$DIMM_INFO" | grep "Size:" | grep -cv "No Module Installed" 2>/dev/null)
        echo -e "${GREEN}Slots totaux  :${RESET} $TOTAL_SLOTS"
        echo -e "${GREEN}Slots occupés :${RESET} $POPULATED"
        echo ""

        # Infos par barrette
        SLOT_NUM=0
        echo "$DIMM_INFO" | awk '
        /Memory Device$/ { slot++ }
        /^\tSize:/ && !/No Module/ { size=$2" "$3; found=1 }
        /^\tType:/ && found { type=$2 }
        /^\tType Detail:/ && found { detail=$0; sub(/^\tType Detail: /,"",detail) }
        /^\tSpeed:/ && found { speed=$2" "$3 }
        /^\tConfigured Memory Speed:/ && found { conf_speed=$0; sub(/^\tConfigured Memory Speed: /,"",conf_speed) }
        /^\tManufacturer:/ && found { mfr=$2 }
        /^\tPart Number:/ && found { pn=$0; sub(/^\tPart Number: /,"",pn) }
        /^\tSerial Number:/ && found { sn=$0; sub(/^\tSerial Number: /,"",sn) }
        /^\tLocator:/ && found && !/Bank/ { loc=$2 }
        /^\tForm Factor:/ && found { ff=$0; sub(/^\tForm Factor: /,"",ff) }
        /^\tRank:/ && found { rank=$2 }
        /^\tData Width:/ && found { dw=$0; sub(/^\tData Width: /,"",dw) }
        /^\tTotal Width:/ && found { tw=$0; sub(/^\tTotal Width: /,"",tw) }
        /^\tVoltage/ && found { volt=$0; sub(/^\t.*Voltage: /,"",volt) }
        /^$/ && found {
            printf "  ── Slot %d (%s) ──\n", slot, loc
            printf "    Capacité           : %s\n", size
            printf "    Type               : %s\n", type
            printf "    Form Factor        : %s\n", ff
            printf "    Vitesse max        : %s\n", speed
            printf "    Vitesse configurée : %s\n", conf_speed
            printf "    Fabricant          : %s\n", mfr
            printf "    Part Number        : %s\n", pn
            printf "    Serial Number      : %s\n", sn
            printf "    Rang               : %s\n", rank
            printf "    Data Width         : %s\n", dw
            printf "    Total Width        : %s\n", tw
            printf "    Voltage            : %s\n", volt
            print ""
            found=0; size=""; type=""; speed=""; conf_speed=""
            mfr=""; pn=""; sn=""; loc=""; ff=""; rank=""
            dw=""; tw=""; volt=""; detail=""
        }
        '

        # ECC ?
        ECC_CHECK=$(echo "$DIMM_INFO" | grep "Error Correction Type" | head -1 | cut -d: -f2 | xargs)
        echo -e "${GREEN}Correction d'erreurs (ECC) :${RESET} $ECC_CHECK"
    else
        echo -e "${YELLOW}Impossible de lire dmidecode (droits root nécessaires).${RESET}"
    fi
else
    echo -e "${RED}dmidecode non disponible. Installe-le (apt install dmidecode).${RESET}"
fi

# ── 3. Configuration canaux (dual/single) ──────────────────
header "Configuration des canaux"

if command -v dmidecode &>/dev/null; then
    BANKS=$(sudo dmidecode -t memory 2>/dev/null | grep "Locator:" | grep -v "Bank" | awk '{print $2}' | sort -u)
    BANK_COUNT=$(echo "$BANKS" | wc -l)

    if [ "$BANK_COUNT" -ge 2 ]; then
        # Vérifier si plus d'une barrette est installée
        INSTALLED=$(sudo dmidecode -t memory 2>/dev/null | grep "Size:" | grep -cv "No Module")
        if [ "$INSTALLED" -ge 2 ]; then
            echo -e "${GREEN}Mode probable :${RESET} Dual Channel ($INSTALLED barrettes détectées)"
        else
            echo -e "${YELLOW}Mode probable :${RESET} Single Channel ($INSTALLED barrette détectée)"
            echo -e "${YELLOW}Conseil : ajouter une 2ème barrette pour du Dual Channel (gain ~20-30%).${RESET}"
        fi
    fi

    # Vérif via decode-dimms si disponible
    if command -v decode-dimms &>/dev/null; then
        echo ""
        echo -e "${GREEN}Détail SPD (decode-dimms) :${RESET}"
        sudo decode-dimms 2>/dev/null | grep -iE "module|speed|width|rank|manufacturer|type" | head -15
    fi
else
    echo -e "${YELLOW}dmidecode non disponible.${RESET}"
fi

# ── 4. Fréquence et timings détectés par le noyau ──────────
header "Fréquence et timings (sysfs / kernel)"

# Via dmesg
if command -v dmesg &>/dev/null; then
    DMESG_MEM=$(sudo dmesg 2>/dev/null | grep -iE "DDR|DRAM|memory.*speed|memory.*clock|memory.*freq" | tail -5)
    if [ -n "$DMESG_MEM" ]; then
        echo -e "${GREEN}Logs noyau :${RESET}"
        echo "$DMESG_MEM"
    else
        echo -e "${YELLOW}Pas d'info fréquence mémoire dans dmesg.${RESET}"
    fi
fi

# Via lshw
if command -v lshw &>/dev/null; then
    echo ""
    echo -e "${GREEN}Résumé lshw :${RESET}"
    sudo lshw -C memory 2>/dev/null | grep -iE "description|size|clock|width|type" | head -20 | sed 's/^/  /'
fi

# ── 5. NUMA ────────────────────────────────────────────────
header "Topologie NUMA"

if command -v numactl &>/dev/null; then
    numactl --hardware 2>/dev/null
elif command -v lscpu &>/dev/null; then
    lscpu | grep -i "NUMA"
else
    echo -e "${YELLOW}numactl non disponible. Installe-le (apt install numactl).${RESET}"
fi

# ── 6. Huge Pages ──────────────────────────────────────────
header "Huge Pages"

if [ -f /proc/meminfo ]; then
    HP_TOTAL=$(grep "^HugePages_Total" /proc/meminfo | awk '{print $2}')
    HP_FREE=$(grep "^HugePages_Free" /proc/meminfo | awk '{print $2}')
    HP_SIZE=$(grep "^Hugepagesize" /proc/meminfo | awk '{print $2, $3}')
    THP=$(cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null)

    echo -e "${GREEN}HugePages total     :${RESET} $HP_TOTAL"
    echo -e "${GREEN}HugePages libres    :${RESET} $HP_FREE"
    echo -e "${GREEN}Taille HugePage     :${RESET} $HP_SIZE"
    echo -e "${GREEN}Transparent HP      :${RESET} $THP"
fi

# ── 7. Pression mémoire et OOM ─────────────────────────────
header "Pression mémoire"

# Swappiness
SWAPPINESS=$(cat /proc/sys/vm/swappiness 2>/dev/null)
echo -e "${GREEN}Swappiness          :${RESET} $SWAPPINESS (0=préfère RAM, 100=préfère swap)"

# Dirty ratio
DIRTY_RATIO=$(cat /proc/sys/vm/dirty_ratio 2>/dev/null)
DIRTY_BG=$(cat /proc/sys/vm/dirty_background_ratio 2>/dev/null)
echo -e "${GREEN}Dirty ratio         :${RESET} $DIRTY_RATIO%"
echo -e "${GREEN}Dirty background    :${RESET} $DIRTY_BG%"

# OOM récents
if command -v dmesg &>/dev/null; then
    OOM=$(sudo dmesg 2>/dev/null | grep -i "out of memory\|oom-killer" | tail -3)
    if [ -n "$OOM" ]; then
        echo ""
        echo -e "${RED}⚠ OOM killer déclenché récemment :${RESET}"
        echo "$OOM"
    else
        echo ""
        echo -e "${GREEN}Aucun OOM killer récent détecté.${RESET}"
    fi
fi

# ── 8. Top consommateurs mémoire ───────────────────────────
header "Top 10 consommateurs mémoire"

echo -e "${GREEN}%-RAM   RSS(Mo)  PID    Commande${RESET}"
ps aux --sort=-%mem | awk 'NR>1 && NR<=11 {
    rss_mb = $6 / 1024;
    printf "  %5.1f%%  %7.1f  %-6s %s\n", $4, rss_mb, $2, $11
}'

# ── 9. Résumé free -h ─────────────────────────────────────
header "Résumé (free -h)"

free -h

echo ""
separator
echo -e "${BOLD}  Scan RAM terminé.${RESET}"
separator
echo ""
