# Data Collection Guidelines

## Public Source Collection

Each member should aim to collect 20 relevant and
unique public documents.

| Member | Category | Starting Source |
|---|---|---|
| Hansith | VPN | https://openvpn.net/community-docs/ |
| Rusandu | Browser | https://support.mozilla.org/en-US/products/firefox |
| Chamupa | Email | https://support.mozilla.org/en-US/products/thunderbird |
| Hareelash | Printer | https://openprinting.github.io/cups/ <br> https://help.ubuntu.com/stable/ubuntu-help/ |
| Aroshi | Writer | https://help.libreoffice.org/ <br> https://documentation.libreoffice.org/ |
| Thakshini | Calc and Impress | https://help.libreoffice.org/ <br> https://documentation.libreoffice.org/ |
| Keshani | Network and connectivity | https://www.cisco.com/c/en/us/docs/technical-documentation/networking.html |

These are candidate starting sources.
Each document must be reviewed individually.

## Requirements

- Collect relevant PDF and HTML documents.
- Record exact document URLs.
- Verify licences and reuse permissions.
- Record publication and collection dates.
- Avoid duplicate or outdated documents.
- Do not collect personal information.
- Use unique document identifiers.

## Document ID Prefixes

- VPN-001
- BROWSER-001
- EMAIL-001
- PRINTER-001
- WRITER-001
- OFFICE-001
- NETWORK-001

## Review Status

- pending
- approved
- rejected

## Directory Usage

- registers/ - Individual source registers.
- raw/ - Downloaded source documents.
- processed/ - Cleaned and chunked documents.
- policies/ - Fictional CeylonTech company policies.
- synthetic/ - Synthetic support tickets and incidents.

Raw and processed documents are excluded from Git
by default. Only permitted materials may be redistributed.

## Synthetic Data

All generated tickets and incidents must be labelled
synthetic and reviewed manually.

Synthetic data must not be represented as real company data.
