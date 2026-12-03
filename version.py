"""Single source of truth for the app version. When bumping, update this file, the Version header in architecture.md, and add a changelog.md entry in the same change."""

__version__ = "1.27.0"


if __name__ == "__main__":
    print(__version__)
