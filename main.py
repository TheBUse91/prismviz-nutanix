"""Point d'entrée de l'exécutable PrismViz (cible PyInstaller)."""
import sys

from prismviz.app import main

if __name__ == "__main__":
    sys.exit(main())
