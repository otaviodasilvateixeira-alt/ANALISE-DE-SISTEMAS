"""Script manual para criar a estrutura inicial do banco."""

from database.connection import initialize_database


if __name__ == "__main__":
    initialize_database()
    print("Banco do TechControl inicializado/atualizado sem apagar dados.")
