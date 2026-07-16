# Judicial Information System

A simple ASP.NET Core application for the secure management of court cases and digital evidence.

## Technologies

- C# / ASP.NET Core MVC
- HTML, CSS, and JavaScript
- SQLite database
- Local directory for storing uploaded files
- SHA-256 integrity verification of digital evidence

## Features

- User authentication
- Role-based dashboard display
- Court case creation, available only to the Chief Inspector
- Court case viewing, available to all roles
- Digital evidence upload, available to the Chief Inspector and Inspector
- Digital evidence viewing, available to all roles
- SHA-256 file verification, available to all roles
- Limiting unsuccessful login attempts
- Passwords are stored as hashes, not in plain text
- File uploads are restricted to permitted file types

## Demo Users

> [!WARNING]
> These credentials are intended exclusively for the local demonstration environment and must not be used in production.

| Role | Username | Password |
|---|---|---|
| Chief Inspector | `glavni` | `Glavni123!` |
| Inspector | `inspektor` | `Inspektor123!` |
| Judge | `sudija` | `Sudija123!` |

## Running the Application

Navigate to the application directory:

```bash
cd src/SecureJudicialSystem.Web
```

Restore the required dependencies:

```bash
dotnet restore
```

Run the application:

```bash
dotnet run
```

Then open the address displayed in the terminal, usually:

```text
https://localhost:5001
```

If the browser reports an issue with the development HTTPS certificate, run:

```bash
dotnet dev-certs https --trust
```

Then start the application again:

```bash
dotnet run
```

## Database and Files

- The SQLite database is automatically created at `App_Data/court_system.db`.
- Digital evidence files are stored in the `UploadedEvidence` directory.
- On the first startup, the application automatically creates three demo users and two sample court cases.

## HTTPS-Only Configuration

The application is configured to listen only on the following HTTPS endpoint:

```text
https://localhost:5001
```

The HTTP endpoint has been removed to prevent the login form from being served over unsecured HTTP traffic or through a local man-in-the-middle proxy.

Session and anti-forgery cookies are configured with the following security attributes:

- `Secure`
- `HttpOnly`
- `SameSite=Strict`

To trust the local HTTPS development certificate and run the application, use:

```powershell
dotnet dev-certs https --trust
dotnet run
```

Open the application only through:

```text
https://localhost:5001
```
