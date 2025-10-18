# DocRegistry

A desktop application for managing document registries, built with PyQt6 and PostgreSQL. The application allows users to manage incoming/outgoing documents, client claims, and administrative tasks such as user and organization management.

## Features
- Create and manage document records (incoming/outgoing).
- Handle client claims.
- Admin interface for managing users, organizations, message directions, and message types.
- PostgreSQL database integration for secure data storage.

## Installation
1. **Clone the repository**:
   ```bash
   git clone git@github.com:liss-fox/DocRegistry.git
   cd DocRegistry
   ```
2. **Set up a virtual environment** (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Set up PostgreSQL**:
   - Install PostgreSQL and create a database (e.g., `docregistry`).
   - Create a user with appropriate privileges (e.g., `docuser` with `CREATEROLE` attribute).
   - Copy `configdb.example.ini` to `configdb.ini` and fill in your database credentials.
5. **Compile Qt resources**:
   ```bash
   pyrcc6 -o resources/resources_rc.py resources/mainResPack.qrc
   ```
6. **Run the application**:
   ```bash
   python src/main.py
   ```

## Requirements
- Python 3.8+
- PyQt6
- psycopg[binary]

## Project Structure
```
DocRegistry/
├── src/                    # Python source files
├── ui/                    # PyQt6 UI files
├── resources/             # Qt resources (icons, .qrc)
├── Screenshots/           # Screenshots for documentation
├── configdb.example.ini   # Database configuration template
├── requirements.txt       # Python dependencies
├── README.md             # English documentation
├── README_ru.md          # Russian documentation
├── LICENSE               # MIT License
├── .gitignore            # Git ignore file
```

## Usage
- Launch the application with `python src/main.py`.
- Log in using your PostgreSQL credentials.
- Use the interface to manage documents, claims, or administrative tasks.

## Screenshots
- Main Page: ![Main Page](Screenshots/MainPage.png)
- All Mails: ![All Mails](Screenshots/AllMails.png)
- Add New Mail: ![Add New Mail](Screenshots/AddNewMail.png)
- Users Page: ![Users Page](Screenshots/UsersPage.png)
- Adding New User: ![Adding New User](Screenshots/AddingNewUser.png)
- Adding New Message Type: ![Adding New Message Type](Screenshots/AddingNewMessageType.png)

## Contributing
Contributions are welcome! Please open an issue or submit a pull request.

## License
MIT License (see [LICENSE](LICENSE))
