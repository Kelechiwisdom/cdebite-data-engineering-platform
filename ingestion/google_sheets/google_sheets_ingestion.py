import google.auth
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets.readonly"
]

SPREADSHEETS = {
    "sheet_1": "1l-ejYfSfJIWyDd7MZ1l4ZaSnkINNXgYAvPiY0GqKbyo",
    "sheet_2": "1GYKJATOucn87dzGeFO9Eksl9cKyH2DHSLZhXTb59P8o",
    "sheet_3": "1bW0XifpuYgN1AeFeksgBG7MO2xggPJ-7V6Y6RMPhCMo",
    "sheet_4": "1eyLy03HGUXdY5OWMG7fyqjyypd08znlhl-6oVwQRFQE"
}

def authenticate_google():

    print("Authenticating with Google...")

    credentials, project_id = google.auth.default(
        scopes=SCOPES
    )

    credentials.refresh(Request())

    print("Google authentication successful!")
    print(f"Google Cloud project: {project_id}")

    return credentials

def discover_spreadsheets(credentials):

    print("\nConnecting to CDEBite spreadsheets...")

    service = build(
        "sheets",
        "v4",
        credentials=credentials
    )

    for name, spreadsheet_id in SPREADSHEETS.items():

        print(f"\nProcessing: {name}")

        try:
            result = service.spreadsheets().get(
                spreadsheetId=spreadsheet_id,
                fields="properties.title,sheets.properties.title"
            ).execute()

            title = result["properties"]["title"]

            print(f"Spreadsheet: {title}")
            print("Worksheets:")

            for worksheet in result.get("sheets", []):

                worksheet_name = worksheet["properties"]["title"]

                print(f"  - {worksheet_name}")

        except Exception as error:

            print(
                f"Unable to access {name}: "
                f"{type(error).__name__}"
            )



def main():

    print("Starting CDEBite Google Sheets ingestion...")

    credentials = authenticate_google()

    discover_spreadsheets(credentials)

    print("\nSpreadsheet discovery completed!")


if __name__ == "__main__":
    main()