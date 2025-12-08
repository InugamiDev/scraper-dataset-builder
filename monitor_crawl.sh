#!/bin/bash
# Monitor all crawlers progress

while true; do
    clear
    echo "=== VIETNAMESE LEGAL DATA CRAWL MONITOR ==="
    echo "Time: $(date)"
    echo ""
    
    # Count files
    VBPL=$(ls /Users/it/Documents/GitHub/scraper-dataset-builder/raw/vbpl/*.txt 2>/dev/null | wc -l | tr -d ' ')
    LV=$(ls /Users/it/Documents/GitHub/scraper-dataset-builder/raw/luatvietnam/*.txt 2>/dev/null | wc -l | tr -d ' ')
    MOJ=$(ls /Users/it/Documents/GitHub/scraper-dataset-builder/raw/moj/*.txt 2>/dev/null | wc -l | tr -d ' ')
    TOAAN=$(find /Users/it/Documents/GitHub/scraper-dataset-builder/raw/toaan -name "*.txt" 2>/dev/null | wc -l | tr -d ' ')
    TOTAL=$((VBPL + LV + MOJ + TOAAN))
    
    echo "Documents Downloaded:"
    echo "  VBPL:        $VBPL / 45,703"
    echo "  LuatVietnam: $LV"
    echo "  MOJ:         $MOJ"
    echo "  Toaan:       $TOAAN"
    echo "  ─────────────────"
    echo "  TOTAL:       $TOTAL"
    echo ""
    
    # Process status
    echo "Crawler Status:"
    VBPL_RUNNING=$(pgrep -f "vbpl_crawler" | wc -l | tr -d ' ')
    LV_RUNNING=$(pgrep -f "luatvietnam_crawler" | wc -l | tr -d ' ')
    MOJ_RUNNING=$(pgrep -f "moj_crawler" | wc -l | tr -d ' ')
    TOAAN_RUNNING=$(pgrep -f "toaan_crawler" | wc -l | tr -d ' ')
    
    [ "$VBPL_RUNNING" -gt 0 ] && echo "  ✓ VBPL crawler running" || echo "  ✗ VBPL crawler stopped"
    [ "$LV_RUNNING" -gt 0 ] && echo "  ✓ LuatVietnam crawler running" || echo "  ✗ LuatVietnam crawler stopped"
    [ "$MOJ_RUNNING" -gt 0 ] && echo "  ✓ MOJ crawler running" || echo "  ✗ MOJ crawler stopped"
    [ "$TOAAN_RUNNING" -gt 0 ] && echo "  ✓ Toaan crawler running" || echo "  ✗ Toaan crawler stopped"
    
    echo ""
    echo "Latest VBPL log:"
    tail -3 /tmp/vbpl_crawl.log 2>/dev/null
    echo ""
    echo "Press Ctrl+C to stop monitoring"
    sleep 10
done
