# Retail DeskMate Home Organizer

The retail DeskMate Home Organizer is a three-disk household collection: Personal, Kitchen, and Financial modules sharing one selector and database runtime. Campaign `application-library-004` assembled the retail set manually in a disposable clone, launched the selector with `TOOLSLCT.PDM`, and opened CookBook and Expense Itemizer.

## Identity

| Item | Value |
| --- | --- |
| Product | DeskMate Home Organizer (retail three-disk set) |
| Publisher | Tandy Corporation |
| Observed release | No release number printed on the examined screens; retail edition distinct from the RSX OEM Home Organizer |
| Category | Household and personal organization |
| Catalog number | 25-1370 |
| Private archives | `DeskMate-Home-Organizer/finance_disk.zip` (289,540 bytes, SHA-256 `b6cc17c6d5ceb200d0f8d2a87258f19df20d8db9fa2b5dc900bdc99ad954bc93`), `kitchen_install_disk.zip` (306,036 bytes, SHA-256 `c82cfc496f97851ecd69b59b338f9c5a3fbb61ede1805c33536fdfc48bec29f4`), `personal_disk.zip` (291,438 bytes, SHA-256 `749acdc0c9c83240ce1cea8b11ed05161a453b0e0fa800b3a66cfbc1c950f0a2`) |
| Working media | `ho-finance-disk1.img` (24 members, SHA-256 `be6790d86925bee780304a4ec3e24ed00bc5a58a67733afc3334cb87beb7e8a2`), `ho-kitchen-disk1.img` (25 members, SHA-256 `5f6f498f4506b382d7d634bc4b7d9219189cd43cd6d2f4f9477e370637b631fa`), `ho-personal-disk1.img` (33 members, SHA-256 `db4f8586c584c74c0221b653a7808bedc26e349acee5515892dc41eda753a779`); rebuilt 720 KiB FAT12 images |
| Architecture | Native DeskMate modules with shared database runtime (`DMHOME.RES`, `DMDB*.RES`, `DMDB.R89`, `DMHELP*.ACC`) and a `TOOLSLCT.PDM` selector |
| Runtime | DeskMate 03.05.00 host; DOS 5.00; VGA; mouse |
| Destination | `C:\HOME` |
| Launcher | `DESK TOOLSLCT.PDM` from `C:\HOME` |
| Baseline | `applib-004-homeorg-20261217` (private, candidate) |
| Stopped disk SHA-256 | `f52a278de3ba13466f0b403c4637bfd281575b39753dd110226ee66027e72c62` |
| Qualification | Manual copy of three disks, native selector and module launches, partial functional testing |

## Installation

The three disk archives contain separate file sets, with a shared `TOOLSLCT.PDM` and shared runtime files repeated on each disk. The `INSTALL.PDM` on the kitchen disk is the full DeskMate system installer, not a Home Organizer setup program, so the campaign did not run it.

1. Boot the clone, set the synthetic date to November 14, 1992, load `MOUSE` and `MDIAG`, and create `C:\HOME`.
2. Mount `ho-kitchen-disk1.img`, copy `A:*.*` to `C:\HOME`, and wait for the 25 files to finish.
3. Mount `ho-finance-disk1.img` and copy its files into `C:\HOME`.
4. Mount `ho-personal-disk1.img` and copy its files into `C:\HOME`.

After the three copies, `C:\HOME` held 58 unique files totaling 1,307,483 bytes, including 13 `.PDM` modules totaling 459,620 bytes, the database and collection `.DB`/`.COL` files, help and tutorial files, and the shared runtime. The working media and copies included the campaign's `MDIAG.COM`. The retail `kitchen_install_disk.zip` disk is identified as the kitchen/install disk in the archive listing; its installer was not used.

## Native session

Running `DESK TOOLSLCT.PDM` from `C:\HOME` opened the Home Organizer selector. The selector presents three columns:

- Personal: Collections, Diary, Home Inventory, Information Center, Itemized List, Travel Planner
- Kitchen: CookBook, Grocery List, Meal Planner
- Financial: Account Information, Checkbook Register, Checkbook Balancer, Expense Itemizer, Financial Notebook, Mathcard

A description panel updates for the highlighted item; Collections was first highlighted. Selecting CookBook and pressing Enter opened the CookBook module, with recipe categories at left, the `Summer Fruit Bowl` recipe selected in `Salads/Dressings`, serving and preparation details, and `Add to Grocery` and `View Recipe` controls. Opening `View Recipe` displayed the full Summer Fruit Bowl card with ingredient and instruction panels. The home icon returned to the selector.

Selecting Expense Itemizer opened a first-launch password prompt; `NO PASSWORD` was chosen. The module then displayed its November 1992 workbook with categories such as `AUT`, a column grid, and `Recipe Card`, `Bar Chart`, and `Pie Chart` controls. No expense or recipe was added, edited, or saved.

## Working screens

The figures show the Home Organizer selector, CookBook, and the bundled Summer Fruit Bowl recipe card. The recipe is vendor-supplied sample content.

## Limitations

- `INSTALL.PDM` was not a Home Organizer installer and was not run; the installation is a manual union of the three retail disks.
- Only the selector, CookBook, recipe view, and Expense Itemizer were opened. No record was saved.
- `.DB`, `.COL`, and shared runtime formats were not analysed.
- The Summer Fruit Bowl recipe is a vendor sample, not synthetic data.

## Research opportunities

- Compare the retail selector and modules with the separately observed RSX OEM Home Organizer selector.
- Examine `.DB` and `.COL` storage for the CookBook, Expense Itemizer, Collections, and Travel Planner.
- Test saving a synthetic recipe or expense entry and reopening it cold.
- Establish the exact retail SKU, printing, and whether `INSTALL.PDM` was intended only for deskMate system installation.

## Sources

- Private TVDog mirror, `DeskMate-Home-Organizer/finance_disk.zip`, `kitchen_install_disk.zip`, and `personal_disk.zip`.
- Native Home Organizer selector, CookBook, recipe card, and Expense Itemizer, observed in the campaign session recorded in [application library 004 evidence](../evidence/application-library-004/README.md) and the [registry](application-library-registry.json).
- [Ecosystem catalog](README.md) and [catalog entry](catalog.json) for the Home Organizer.
