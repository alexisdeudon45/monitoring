#!/bin/bash
# ============================================================
# disk_info.sh — Affiche les caractéristiques des disques
# Usage : chmod +x disk_info.sh && ./disk_info.sh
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

# ── 1. Disques détectés ─────────────────────────────────────
header "Disques détectés"

if command -v lsblk &>/dev/null; then
    echo -e "${GREEN}Nom        Type    Taille  RM  RO  Modèle${RESET}"
    lsblk -d -o NAME,TYPE,SIZE,RM,RO,MODEL 2>/dev/null | tail -n +2
else
    echo -e "${RED}lsblk non disponible.${RESET}"
fi

# ── 2. Détails par disque ───────────────────────────────────
header "Détails par disque"

for DISK in /sys/block/sd* /sys/block/nvme* /sys/block/mmcblk*; do
    [ -d "$DISK" ] || continue
    DEV=$(basename "$DISK")
    DEV_PATH="/dev/$DEV"

    echo ""
    echo -e "${CYAN}  ━━ /dev/$DEV ━━${RESET}"

    # Modèle
    MODEL=$(cat "$DISK/device/model" 2>/dev/null | xargs)
    [ -z "$MODEL" ] && MODEL=$(cat "$DISK/device/name" 2>/dev/null | xargs)
    [ -n "$MODEL" ] && echo -e "  ${GREEN}Modèle          :${RESET} $MODEL"

    # Fabricant
    VENDOR=$(cat "$DISK/device/vendor" 2>/dev/null | xargs)
    [ -n "$VENDOR" ] && echo -e "  ${GREEN}Fabricant        :${RESET} $VENDOR"

    # Firmware
    FW=$(cat "$DISK/device/firmware_rev" 2>/dev/null | xargs)
    [ -z "$FW" ] && FW=$(cat "$DISK/device/rev" 2>/dev/null | xargs)
    [ -n "$FW" ] && echo -e "  ${GREEN}Firmware         :${RESET} $FW"

    # Taille
    SECTORS=$(cat "$DISK/size" 2>/dev/null)
    if [ -n "$SECTORS" ] && [ "$SECTORS" -gt 0 ]; then
        SIZE_BYTES=$((SECTORS * 512))
        SIZE_GB=$((SIZE_BYTES / 1000000000))
        SIZE_GIB=$((SIZE_BYTES / 1073741824))
        echo -e "  ${GREEN}Capacité         :${RESET} ${SIZE_GB} Go (${SIZE_GIB} GiB)"
    fi

    # Type (rotationnel = HDD, non = SSD)
    ROTATIONAL=$(cat "$DISK/queue/rotational" 2>/dev/null)
    if [ "$ROTATIONAL" = "0" ]; then
        echo -e "  ${GREEN}Type             :${RESET} SSD (Solid State)"
    elif [ "$ROTATIONAL" = "1" ]; then
        echo -e "  ${GREEN}Type             :${RESET} HDD (disque mécanique)"
    fi

    # Interface / Transport
    if [[ "$DEV" == nvme* ]]; then
        echo -e "  ${GREEN}Interface        :${RESET} NVMe (PCIe)"
        # Détails NVMe
        NVME_CTRL="/sys/class/nvme/${DEV%n*}"
        if [ -d "$NVME_CTRL" ]; then
            SERIAL=$(cat "$NVME_CTRL/serial" 2>/dev/null | xargs)
            FW_NV=$(cat "$NVME_CTRL/firmware_rev" 2>/dev/null | xargs)
            TRANSPORT=$(cat "$NVME_CTRL/transport" 2>/dev/null | xargs)
            [ -n "$SERIAL" ] && echo -e "  ${GREEN}Numéro de série  :${RESET} $SERIAL"
            [ -n "$FW_NV" ] && echo -e "  ${GREEN}Firmware NVMe    :${RESET} $FW_NV"
            [ -n "$TRANSPORT" ] && echo -e "  ${GREEN}Transport        :${RESET} $TRANSPORT"
        fi

        # Liens PCIe (gen + width)
        NVME_DEV=$(basename "$(readlink -f "$DISK/device" 2>/dev/null)")
        PCIE_PATH=$(find /sys/devices -name "$NVME_DEV" -type d 2>/dev/null | head -1)
        if [ -n "$PCIE_PATH" ]; then
            CUR_SPEED=$(cat "$PCIE_PATH/current_link_speed" 2>/dev/null)
            CUR_WIDTH=$(cat "$PCIE_PATH/current_link_width" 2>/dev/null)
            MAX_SPEED=$(cat "$PCIE_PATH/max_link_speed" 2>/dev/null)
            MAX_WIDTH=$(cat "$PCIE_PATH/max_link_width" 2>/dev/null)
            [ -n "$CUR_SPEED" ] && echo -e "  ${GREEN}PCIe actuel      :${RESET} ${CUR_SPEED} x${CUR_WIDTH}"
            [ -n "$MAX_SPEED" ] && echo -e "  ${GREEN}PCIe max         :${RESET} ${MAX_SPEED} x${MAX_WIDTH}"
        fi
    elif [[ "$DEV" == sd* ]]; then
        LINK=$(readlink -f "$DISK/device" 2>/dev/null)
        if echo "$LINK" | grep -qi "ata\|sata"; then
            echo -e "  ${GREEN}Interface        :${RESET} SATA"
        elif echo "$LINK" | grep -qi "usb"; then
            echo -e "  ${GREEN}Interface        :${RESET} USB"
        else
            echo -e "  ${GREEN}Interface        :${RESET} SCSI/Autre"
        fi
    fi

    # Scheduler
    SCHED=$(cat "$DISK/queue/scheduler" 2>/dev/null)
    [ -n "$SCHED" ] && echo -e "  ${GREEN}Scheduler I/O    :${RESET} $SCHED"

    # Queue depth
    QDEPTH=$(cat "$DISK/device/queue_depth" 2>/dev/null)
    [ -n "$QDEPTH" ] && echo -e "  ${GREEN}Queue depth      :${RESET} $QDEPTH"

    # Taille secteur logique / physique
    LOG_SEC=$(cat "$DISK/queue/logical_block_size" 2>/dev/null)
    PHY_SEC=$(cat "$DISK/queue/physical_block_size" 2>/dev/null)
    [ -n "$LOG_SEC" ] && echo -e "  ${GREEN}Secteur logique  :${RESET} ${LOG_SEC} octets"
    [ -n "$PHY_SEC" ] && echo -e "  ${GREEN}Secteur physique :${RESET} ${PHY_SEC} octets"

done

# ── 3. S.M.A.R.T. ──────────────────────────────────────────
header "Santé S.M.A.R.T."

if command -v smartctl &>/dev/null; then
    for DISK_DEV in /dev/sd? /dev/nvme?n?; do
        [ -b "$DISK_DEV" ] || continue
        echo ""
        echo -e "${CYAN}  ━━ $DISK_DEV ━━${RESET}"

        SMART_OUT=$(sudo smartctl -a "$DISK_DEV" 2>/dev/null)

        # Santé globale
        HEALTH=$(echo "$SMART_OUT" | grep -i "overall-health\|SMART Health Status" | head -1)
        [ -n "$HEALTH" ] && echo -e "  ${GREEN}État global      :${RESET} $HEALTH"

        # Température
        TEMP=$(echo "$SMART_OUT" | grep -iE "^194|Temperature:" | head -1)
        [ -n "$TEMP" ] && echo -e "  ${GREEN}Température      :${RESET} $TEMP"

        # Heures d'utilisation
        HOURS=$(echo "$SMART_OUT" | grep -iE "^  9|Power_On_Hours|Power On Hours" | head -1)
        [ -n "$HOURS" ] && echo -e "  ${GREEN}Heures ON        :${RESET} $HOURS"

        # Cycles d'allumage
        CYCLES=$(echo "$SMART_OUT" | grep -iE "^  12|Power_Cycle_Count|Power Cycles" | head -1)
        [ -n "$CYCLES" ] && echo -e "  ${GREEN}Cycles ON/OFF    :${RESET} $CYCLES"

        # Données écrites (SSD)
        WRITTEN=$(echo "$SMART_OUT" | grep -iE "Total_LBAs_Written\|Data Units Written\|Host_Writes" | head -1)
        [ -n "$WRITTEN" ] && echo -e "  ${GREEN}Données écrites  :${RESET} $WRITTEN"

        # Données lues
        READ=$(echo "$SMART_OUT" | grep -iE "Total_LBAs_Read\|Data Units Read\|Host_Reads" | head -1)
        [ -n "$READ" ] && echo -e "  ${GREEN}Données lues     :${RESET} $READ"

        # Usure SSD
        WEAR=$(echo "$SMART_OUT" | grep -iE "Wear_Leveling\|Percentage Used\|Media_Wearout" | head -1)
        [ -n "$WEAR" ] && echo -e "  ${GREEN}Usure            :${RESET} $WEAR"

        # Erreurs
        ERRORS=$(echo "$SMART_OUT" | grep -iE "Reallocated_Sector\|Uncorrectable\|Offline_Uncorrectable\|Media.Errors\|Critical Warning" | head -5)
        if [ -n "$ERRORS" ]; then
            echo -e "  ${GREEN}Erreurs          :${RESET}"
            echo "$ERRORS" | sed 's/^/    /'
        fi
    done
else
    echo -e "${YELLOW}smartctl non disponible. Installe smartmontools (apt install smartmontools).${RESET}"
fi

# ── 4. NVMe détails (nvme-cli) ─────────────────────────────
header "Détails NVMe (nvme-cli)"

if command -v nvme &>/dev/null; then
    for NVME_DEV in /dev/nvme?n?; do
        [ -b "$NVME_DEV" ] || continue
        echo ""
        echo -e "${CYAN}  ━━ $NVME_DEV ━━${RESET}"

        # ID du contrôleur
        CTRL_DEV="${NVME_DEV%n*}"
        sudo nvme id-ctrl "$CTRL_DEV" 2>/dev/null | grep -iE "^mn|^sn|^fr|^tnvmcap|^unvmcap|^mt|^nn" | sed 's/^/  /'

        echo ""
        echo -e "  ${GREEN}SMART/Health :${RESET}"
        sudo nvme smart-log "$NVME_DEV" 2>/dev/null | grep -iE "temperature|percentage|data_units|power_on|unsafe|media_errors|critical" | sed 's/^/    /'
    done
else
    echo -e "${YELLOW}nvme-cli non disponible. Installe-le (apt install nvme-cli).${RESET}"
fi

# ── 5. Partitions et systèmes de fichiers ───────────────────
header "Partitions et systèmes de fichiers"

if command -v lsblk &>/dev/null; then
    echo -e "${GREEN}Nom         Taille  Type  FS        Montage${RESET}"
    lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS 2>/dev/null
fi

# ── 6. Espace disque ───────────────────────────────────────
header "Espace disque (df)"

df -hT -x tmpfs -x devtmpfs -x squashfs -x overlay 2>/dev/null

# ── 7. TRIM / fstrim ──────────────────────────────────────
header "Support TRIM"

for DISK in /sys/block/sd* /sys/block/nvme*; do
    [ -d "$DISK" ] || continue
    DEV=$(basename "$DISK")
    DISCARD=$(cat "$DISK/queue/discard_granularity" 2>/dev/null)
    if [ -n "$DISCARD" ] && [ "$DISCARD" -gt 0 ]; then
        echo -e "  ${GREEN}/dev/$DEV :${RESET} TRIM supporté (granularité: ${DISCARD} octets)"
    else
        echo -e "  ${YELLOW}/dev/$DEV :${RESET} TRIM non supporté"
    fi
done

# Timer fstrim
FSTRIM_TIMER=$(systemctl is-active fstrim.timer 2>/dev/null)
echo ""
echo -e "${GREEN}fstrim.timer :${RESET} $FSTRIM_TIMER"

# ── 8. Benchmark rapide (optionnel) ────────────────────────
header "Benchmark rapide (lecture séquentielle)"

echo -e "${YELLOW}Lecture séquentielle avec hdparm (requiert sudo) :${RESET}"
if command -v hdparm &>/dev/null; then
    for DISK_DEV in /dev/sd? /dev/nvme?n?; do
        [ -b "$DISK_DEV" ] || continue
        echo ""
        echo -e "${CYAN}  ━━ $DISK_DEV ━━${RESET}"
        sudo hdparm -t --direct "$DISK_DEV" 2>/dev/null | grep "Timing" | sed 's/^/  /'
    done
else
    echo -e "${YELLOW}hdparm non disponible. Installe-le (apt install hdparm).${RESET}"
    echo -e "${YELLOW}Alternative : sudo dd if=/dev/nvme0n1 of=/dev/null bs=1M count=1024 status=progress${RESET}"
fi

# ── 9. I/O en cours ───────────────────────────────────────
header "Activité I/O actuelle"

if command -v iostat &>/dev/null; then
    iostat -dxh 1 1 2>/dev/null | tail -n +4
else
    echo -e "${YELLOW}iostat non disponible. Installe sysstat (apt install sysstat).${RESET}"
    # Fallback /proc/diskstats
    echo ""
    echo -e "${GREEN}Depuis /proc/diskstats :${RESET}"
    echo -e "  ${GREEN}Device    Reads     Writes${RESET}"
    cat /proc/diskstats 2>/dev/null | awk '$3 ~ /^(sd|nvme|mmcblk)/ {
        printf "  %-10s %10s %10s\n", $3, $4, $8
    }'
fi

# ── 10. Résumé complet lsblk ──────────────────────────────
header "Résumé complet (lsblk)"

lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL,SERIAL,ROTA,DISC-GRAN,SCHED 2>/dev/null

echo ""
separator
echo -e "${BOLD}  Scan disque terminé.${RESET}"
separator
echo ""
