# Makefile silencioso para CANSAT_SDR_ (sin carpeta scripts/ externa)
SHELL := /usr/bin/env bash
export PATH := /usr/local/texlive/2026/bin/x86_64-linux:$(HOME)/.local/bin:$(PATH)

PY := $(shell [ -x "$(HOME)/miniconda3/bin/python3" ] && echo "$(HOME)/miniconda3/bin/python3" || command -v python3)
GR_PY := $(shell /usr/bin/python3 -c "import gnuradio" 2>/dev/null && echo "/usr/bin/python3" || echo "$(PY)")
FQBN := arduino:avr:pro:cpu=8MHzatmega328
LIBS := firmware/libraries

# Ejecuta un comando ruidoso guardando la salida en /tmp/cansat_<nombre>.log
# (1 línea limpia en éxito; últimas 20 líneas en fallo).
define Q
	@name="$(1)"; log="/tmp/cansat_$${name}.log"; \
	if $(2) >"$$log" 2>&1; then \
		sum=""; \
		if grep -q "Sketch uses" "$$log"; then sum=" — $$(grep -E 'Sketch uses|Global variables' "$$log" | tr '\n' ' ' | sed 's/  */ /g; s/ $$//')"; fi; \
		echo "✓ $${name}$${sum}"; \
	else \
		rc=$$?; echo "✗ $${name} FALLÓ (exit $$rc) — log: $$log" >&2; \
		grep -n -E "^!|Error:|ERROR:|Undefined control sequence|File .* not found|error:" "$$log" | head -n 25 >&2 || true; \
		tail -n 20 "$$log" >&2; exit $$rc; \
	fi
endef

.PHONY: help figuras-3d guia guia-3d radio resiliencia lego montaje catalogo pdfs decod sx1231 fw fw-res fw-mision web web-3d sdr-rx sdr-sim web-shot preview check

help:
	@printf "Objetivos disponibles:\n"
	@printf "  make figuras-3d   Regenera figuras y mapas 3D para guia/guia_3D.pdf\n"
	@printf "  make guia         Alias de make guia-3d\n"
	@printf "  make guia-3d      Regenera figuras 3D y compila guia/guia_3D.pdf\n"
	@printf "  make radio        Regenera figuras (2D/3D/espectrogramas) y compila guia_radio.pdf\n"
	@printf "  make resiliencia  Compila pruebas_resiliencia/informe_resiliencia.pdf\n"
	@printf "  make montaje      Regenera renders 3D y compila montaje_lego/montaje.pdf\n"
	@printf "  make lego         Alias de make montaje\n"
	@printf "  make catalogo     Regenera catálogo 3D -> catalogo_piezas_3d.pdf\n"
	@printf "  make pdfs         Compila los 4 PDFs principales\n"
	@printf "  make fw           Compila tx_resiliencia, tx_node y rx_node (Pro Mini 3.3V)\n"
	@printf "  make fw-mision    Compila cansat_mision (SD + Adafruit BMP280/BusIO/Sensor)\n"
	@printf "  make fw-res       Compila solo pruebas_resiliencia/firmware/tx_resiliencia\n"
	@printf "  make decod        Nota técnica de decodificación SDR (panel_web/decodificacion_sdr.pdf)\n"
	@printf "  make sx1231       Nota del receptor SX1231H en software (panel_web/receptor_sx1231.pdf)\n"
	@printf "  make web          Sirve panel_web/ en http://localhost:8000\n"
	@printf "  make web-3d       Exporta modelo CAD 3D a panel_web/placa_3d_data.js\n"
	@printf "  make sdr-rx       Receptor GNU Radio (auto RTL-SDR/Soapy) + web :8000 / WS :8765\n"
	@printf "  make sdr-sim      Receptor GNU Radio (simulador FSK/GFSK) + web :8000\n"
	@printf "  make web-shot     Capturas PNG headless de panel_web en /tmp/\n"
	@printf "  make preview PDF=guia/guia_3D.pdf FROM=1 TO=2   Rasteriza páginas en /tmp/pdf_preview/\n"
	@printf "  make check        Comprobación rápida de salud del repositorio\n"

figuras-3d:
	$(call Q,figs_3d_piezas,$(PY) guia/scripts/figuras_3d_piezas.py)
	$(call Q,figs_3d_placas,$(PY) guia/scripts/figuras_3d_placas.py)

guia: guia-3d

guia-3d: figuras-3d
	$(call Q,guia_3d_pdf,bash -c 'cd guia && mkdir -p .aux_3d/frontmatter .aux_3d/capitulos && latexmk -pdf -interaction=nonstopmode -outdir=.aux_3d guia_3D.tex && cp .aux_3d/guia_3D.pdf guia_3D.pdf')
	@pdfinfo guia/guia_3D.pdf | awk '/Pages:/ {printf "  -> guia/guia_3D.pdf (%s págs.)\n", $$2}'

radio:
	$(call Q,radio_figs,bash -c 'cd kit/rfm69hw/guia_radio && $(PY) figuras.py')
	$(call Q,radio_pdf,bash -c 'cd kit/rfm69hw/guia_radio && latexmk -pdf -interaction=nonstopmode guia_radio.tex')
	@pdfinfo kit/rfm69hw/guia_radio/guia_radio.pdf | awk '/Pages:/ {printf "  -> guia_radio.pdf (%s págs.)\n", $$2}'

decod:
	$(call Q,decod_figs,bash -c 'cd panel_web/doc && $(GR_PY) figuras.py')
	$(call Q,decod_pdf,bash -c 'cd panel_web/doc && mkdir -p .aux && latexmk -pdf -interaction=nonstopmode -outdir=.aux decodificacion_sdr.tex && cp .aux/decodificacion_sdr.pdf ../decodificacion_sdr.pdf')
	@pdfinfo panel_web/decodificacion_sdr.pdf | awk '/Pages:/ {printf "  -> decodificacion_sdr.pdf (%s págs.)\n", $$2}'

sx1231:
	$(call Q,sx_figs,bash -c 'cd panel_web/doc && $(GR_PY) figuras_sx.py')
	$(call Q,sx_pdf,bash -c 'cd panel_web/doc && mkdir -p .aux && latexmk -pdf -interaction=nonstopmode -outdir=.aux receptor_sx1231.tex && cp .aux/receptor_sx1231.pdf ../receptor_sx1231.pdf')
	@pdfinfo panel_web/receptor_sx1231.pdf | awk '/Pages:/ {printf "  -> receptor_sx1231.pdf (%s págs.)\n", $$2}'

resiliencia:
	$(call Q,resil_pdf,bash -c 'cd pruebas_resiliencia/informe && mkdir -p .aux && latexmk -pdf -interaction=nonstopmode -outdir=.aux informe_resiliencia.tex && cp .aux/informe_resiliencia.pdf ../informe_resiliencia.pdf')
	@pdfinfo pruebas_resiliencia/informe_resiliencia.pdf | awk '/Pages:/ {printf "  -> informe_resiliencia.pdf (%s págs.)\n", $$2}'

montaje:
	$(call Q,montaje_3d,$(PY) montaje_lego/generar_montaje.py)
	$(call Q,montaje_pdf,bash -c 'cd montaje_lego && mkdir -p .aux && latexmk -pdf -interaction=nonstopmode -outdir=.aux montaje.tex && cp .aux/montaje.pdf montaje.pdf')
	@pdfinfo montaje_lego/montaje.pdf | awk '/Pages:/ {printf "  -> montaje_lego/montaje.pdf (%s págs.)\n", $$2}'

lego: montaje

catalogo:
	$(call Q,catalogo_3d,$(PY) montaje_lego/generar_catalogo_piezas.py)
	$(call Q,catalogo_pdf,bash -c 'cd montaje_lego && mkdir -p .aux && latexmk -pdf -interaction=nonstopmode -outdir=.aux catalogo_piezas_3d.tex && cp .aux/catalogo_piezas_3d.pdf catalogo_piezas_3d.pdf')
	@pdfinfo montaje_lego/catalogo_piezas_3d.pdf | awk '/Pages:/ {printf "  -> catalogo_piezas_3d.pdf (%s págs.)\n", $$2}'

pdfs: guia-3d radio resiliencia montaje

fw-res:
	$(call Q,fw_tx_resiliencia,arduino-cli compile --fqbn $(FQBN) --libraries $(LIBS) pruebas_resiliencia/firmware/tx_resiliencia/tx_resiliencia.ino)

fw-mision:
	$(call Q,fw_cansat_mision,arduino-cli compile --fqbn $(FQBN) --libraries $(LIBS) --libraries kit/bmp280/codigo --library kit/microsd_hw125/codigo/SD-1.3.0 firmware/cansat_mision/cansat_mision.ino)

fw: fw-res
	$(call Q,fw_tx_node,arduino-cli compile --fqbn $(FQBN) --libraries $(LIBS) firmware/tx_node/tx_node.ino)
	$(call Q,fw_rx_node,arduino-cli compile --fqbn $(FQBN) --libraries $(LIBS) firmware/rx_node/rx_node.ino)

web-3d:
	$(call Q,web_3d,$(PY) panel_web/export_placa_3d.py)

web:
	@echo "Panel Web Serial en http://localhost:8000 (TX: /index.html · SDR: /sdr.html)"
	@$(PY) -m http.server 8000 --directory panel_web

sdr-rx:
	@echo "Receptor GNU Radio (auto SDR) + Web en http://localhost:8000/sdr.html (WS :8765)"
	@$(GR_PY) panel_web/sdr_receiver_gr.py --source auto --http-port 8000 --ws-port 8765

sdr-sim:
	@echo "Receptor GNU Radio (simulador FSK/GFSK) + Web en http://localhost:8000/sdr.html (WS :8765)"
	@$(GR_PY) panel_web/sdr_receiver_gr.py --source sim --http-port 8000 --ws-port 8765

web-shot:
	$(call Q,web_shot_tx,google-chrome --headless=new --no-sandbox --disable-gpu --window-size=1280,920 --screenshot=/tmp/panel_web_check.png "file://$(CURDIR)/panel_web/index.html")
	$(call Q,web_shot_sdr,google-chrome --headless=new --no-sandbox --disable-gpu --window-size=1280,960 --screenshot=/tmp/panel_sdr_check.png "file://$(CURDIR)/panel_web/sdr.html")
	$(call Q,web_shot_67,google-chrome --headless=new --no-sandbox --disable-gpu --window-size=1280,920 --screenshot=/tmp/panel_67_check.png "file://$(CURDIR)/panel_web/simple.html")
	@echo "  -> /tmp/panel_web_check.png  /tmp/panel_sdr_check.png  /tmp/panel_67_check.png"

preview:
	@test -n "$(PDF)" || (echo "Uso: make preview PDF=guia/guia_3D.pdf FROM=1 TO=2" && exit 1)
	@rm -rf /tmp/pdf_preview && mkdir -p /tmp/pdf_preview
	@pdftoppm -png -r 130 $(if $(FROM),-f $(FROM),) $(if $(TO),-l $(TO),) "$(PDF)" /tmp/pdf_preview/p
	@ls -1 /tmp/pdf_preview/

check: fw-res
	@for f in guia/guia_3D.pdf kit/rfm69hw/guia_radio/guia_radio.pdf pruebas_resiliencia/informe_resiliencia.pdf montaje_lego/montaje.pdf panel_web/index.html LICENSE THIRD_PARTY.md AGENTS.md CLAUDE.md; do \
		test -e "$$f" && echo "✓ $$f" || (echo "✗ FALTA $$f" && exit 1); \
	done
	@test -L CLAUDE.md && test -L .claude/skills && echo "✓ Enlaces compartidos Antigravity <-> Claude OK"
