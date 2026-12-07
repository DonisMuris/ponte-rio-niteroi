.PHONY: all baixar data docs check build dev

all: docs build

baixar:
	python etl/baixar.py

data: baixar
	python etl/build.py

docs: data
	python etl/perfil.py

check:
	node scripts/validate-palette.mjs

build: check
	npm run build

dev: check
	npm run dev
