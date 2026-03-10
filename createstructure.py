import os

# Base project structure
structure = {
    "app": {
        "__init__.py": "",
        "models": {
            "__init__.py": "",
            "user.py": "",
            "book.py": ""
        },
        "routes": {
            "__init__.py": "",
            "main.py": "",
            "auth.py": "",
            "books.py": "",
            "recommendations.py": ""
        }
    },
    "run.py": ""
}


def create_structure(base_path, structure_dict):
    for name, content in structure_dict.items():
        path = os.path.join(base_path, name)

        if isinstance(content, dict):
            # It's a folder
            os.makedirs(path, exist_ok=True)
            print(f"✓ Folder created: {path}")
            create_structure(path, content)
        else:
            # It's a file
            if not os.path.exists(path):
                with open(path, "w") as f:
                    f.write(content)
                print(f"✓ File created: {path}")
            else:
                print(f"⚠ File already exists: {path}")


if __name__ == "__main__":
    project_root = os.getcwd()
    print("\nCreating Flask project structure...\n")
    create_structure(project_root, structure)
    print("\n✅ Project structure setup complete!\n")
