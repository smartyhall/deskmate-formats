# DeskMate Telecom 006 documentary crosswalk

Campaign `telecommunications-006`, branch
`freebuff/deskmate-telecom-documentation-crosswalk`, base commit
`7fd74de96b4378dc02c9f8fe179fe34158ca8ffe` (the remote `main` at campaign
start). This is the Phase A deliverable of
[Telecommunications 006](deskmate-telecom-006.md): the intended native
file-transfer workflow as the vendor documents it, mapped to the controls this
laboratory can reach, with the experiment each row was expected to settle.

The crosswalk is written from the manuals, not from our results. Where a native
observation differs from the text it says so and links to the report; it never
rewrites the documentation to match what the emulated application did.

## Documentary sources

| Source | Identity | Archive digests |
| --- | --- | --- |
| `dmman` | *DeskMate User's Reference*, Tandy Corporation, Copyright 1984, 1991. Telecom chapter, printed pages 113–125 | `dmman.zip` SHA-256 `1661f8e6248b8dbba9926543de0009cede01acdd1849afa7742e87464d677142`; extracted `dmman.pdf` SHA-256 `2df87b2cbdb0f09a98624ec3a6a8a490d8f6a21ecf7c586548166cbda252641a` |
| `pdmman` | *Personal DeskMate / DeskMate 3.0x Reference*, Tandy Corporation. Telecom chapter 19, reference pages 233–247 | `pdmman.zip` SHA-256 begins `05c6e81d` (prefix recorded at acquisition; the full digest was not re-read this campaign); extracted `pdmman.pdf` |
| `dmport` | Michael A. Banks, "PC-Link and Telecom to Go with DeskMate", 1990/1991, third-party field guide with a conditional reproduction grant | `dmport.zip` SHA-256 begins `79601f96` (prefix recorded at acquisition); `DMPORT.TXT` 6016 bytes SHA-256 `580d7d06b5f789acd2b0192d20531e7975a283e82575ef51cf475f5c9c70131d` |
| native help | `TELECOM.HLP` from the installed DeskMate 3.05 (Phase F of the report) | 27648 bytes SHA-256 `d78ef6d6863cf2188aabb304f0f9c190c01c1dde4e8f3d6ecd6264751b7209a2` |

The 1988 second-edition archive requested by the campaign brief,
`Tandy Deskmate 3.0x Manual.7z`, is **not present** in the laboratory holdings.
A depth-six search of `C:/DeskMateLab` excluding the TVDog mirror and
`sources/`, plus a recursive listing of `sources/`, found no DeskMate `.7z`.
It was not downloaded during the campaign. The available second text is
`pdmman`, a Personal DeskMate and DeskMate 3.0x reference whose Telecom chapter
covers the same surface; its page numbers are its own and are cited separately,
so no 1988 page range is claimed anywhere in this report.

## Crosswalk

Each row states the documented operation, the wording and page that define it,
the native control the laboratory actually has, and what the campaign observed.

### 1. Establishing a communications session

Documented: a communication session is a Call. `Call` "[t]ells Telecom to dial
a telephone number of up to 30 digits when running the autolog file", and the
number is typed at the `Phone number:` prompt (1991 ref p. 119). In the terminal
the session is announced by the application switching to the terminal screen,
which has "no title bar or menu bar" (1991 ref p. 125).

Native: `Commands` → `Call…` inserts a `Call` row with the number in the
`Parameters` column; a second row type, `Wait`, is the answerer's equivalent.
`Ctrl+E` on the selected list executes it. The status line then reads `On Line`.

Expected observation: one dial, `RING` at the answerer, `CONNECT 300` at both,
and a terminal on each station. Observed: yes, in every session (S1–S8); see the
report's session table.

### 2. Switching screens with `Alt+C`

Documented: "When you are connected to another system and are communicating
with it, you see the terminal screen. To use the Buffer (F4) and Options (F5)
Menus, you must return to the command screen by pressing ALT+C." (1991 ref
p. 125). The command screen "let[s] you issue commands to DeskMate without
interrupting your communications session", and "You can return to the terminal
screen by using the Options Menu's (F5) Terminal option." (same page).

Native: `Alt+C` from the online terminal; the Options menu carries a `Terminal`
item; the terminal's own footer reads `Commands Alt+C`.

Expected observation: the connection survives both transitions and the terminal
still accepts input afterwards. Observed: `Alt+C` worked from the idle online
terminal and `Ctrl+T` returned to it with the session intact; `Alt+C` did
nothing while the application was `Processing` an autolog row (S2, S3).

### 3. `Options` (F5) → `Transfer file` during an established connection

Documented: "The Options Menu (F5) options let you manually transfer a file,
display the terminal screen, and disconnect the telephone line." `Transfer file`
"lets you set up transfer files manually for use in sending or receiving files"
(1991 ref p. 123). The same page is the main documentation of the manual route;
the reference's task list pairs it with the automatic one as "Transfer a File
Manually" and "Transfer a File Automatically".

Native: `F5` opens `Options`, whose first item is `Transfer file`; the dialog is
titled `Transfer File` and is the same dialog the autolog row opens.

Expected observation: the dialog opens over an online session, not over a
connection dialog, and the session is unaffected. Observed: `F5` alone left the
menu open with the highlight on `Transfer file`; a bare `Enter` did not activate
it. The reliable keyboard route this laboratory established is `F5`, then `T`
(the mnemonic), then `Enter`.

### 4. `Commands` (F3) → `Transfer` inside an autolog

Documented: the automatic route is the autolog `Commands` → `Transfer` task,
listed with the manual one under "Telecom Tasks" as "Transfer a File
Automatically"; inside an autolog, "1. Select Transfer from the Commands Menu
(F3). A dialog box appears." (1991 ref p. 120).

Native: the same `Transfer File` dialog, reached from the autolog command list;
the accepted row reads `"file",S|R,A,<seconds> seconds` in the grid.

Expected observation: the row is a list command that executes like `Call` and
`Wait`, and its dialog is indistinguishable from the manual one. Observed: the
dialog is the same; the row's third field stayed `A` even with `Xmodem`
selected in 003–005, and this campaign did not re-test that field.

### 5. ASCII transfer options

Documented: after choosing `Send` or `Receive`, "4. Choose one of the following:
ASCII to use the ASCII file transfer protocol … Xmodem to use this special
file-transfer protocol. If you choose Xmodem, the other system must also use the
Xmodem protocol." Then, "5. If you chose ASCII, you can choose one of the
following options": `Add line feed after carriage return`, `Strip line feed
after carriage return`, `Straight ASCII transfer`, which "strip[s] all non-ASCII
codes from the file. It also tells Telecom to automatically end the transfer and
close the transferred file when the program sends or receives an end-of-file
character." (1991 ref p. 120, repeated on p. 123).

Native: the `ASCII` radio plus three checkboxes; the dialog opens with
`Straight ASCII transfer` set and the other two clear.

Expected observation: `Straight ASCII` alone preserves CR LF and stops at an
in-file `0x1a`; `Add line feed` doubles the LF after each CR; `Strip line feed`
removes it. Observed: only the sender's wire behaviour could be measured
(113 bytes, CR LF intact, no terminating `0x1a`); the receiver never wrote the
arriving bytes, so the option matrix is documented and unmeasured.

### 6. The receiver's `Command to start transfer` and `Add carriage return`

Documented: "6. At the Command to start transfer: prompt, type the command (up
to 24 characters) needed to indicate to the host that your computer is ready to
receive the ASCII file. (This option is only available when you are receiving an
ASCII file.) 7. Choose Add carriage return to add a carriage return for the
command in Step 6 if required." (1991 ref p. 120). The Personal DeskMate
reference says the same in its own words: "you can use the keyboard to signal
the remote computer that it can begin the transfer" (pdmman p. 247).

Native: the field is present and inactive until `Receive` + `ASCII` are chosen;
it accepts typed text and displays it (`GO6` was visibly entered in S8).

Expected observation: arming the receive transmits the typed command, optionally
followed by CR, so the sender can start on that signal. Observed: the field
accepted the text, but exactly one byte crossed from the receiver (`0x47`, the
first character of `GO6`) and nothing followed; the destination file stayed
empty. The one-byte transmit pattern also appeared in sessions where no command
was set (`0x0d`, `0x20`).

### 7. `Wait for string`

Documented: `Wait` "tells Telecom to wait for a response from the host system or
for a certain number of seconds to elapse, before disconnecting", with the note
that "Telecom automatically uses 30 seconds as its wait time"; the two choices
are `Wait for string:` — the characters expected from the other system plus a
timeout — and `Wait for time period:` (1991 ref p. 119). On timeout the operator
chooses `Stop Auto Log`, `Continue`, or `Exit` (1991 ref p. 120).

Native: the row renders as `Wait For "<string>", <n> seconds`; the string field
takes keyboard text unreliably in this edition.

Expected observation: a distinctive string completes the row immediately, and a
non-matching string lets the timeout elapse. Observed: every row this campaign
and 002–005 created still displays `Wait For "", 30 seconds`, including rows
built by a scripted `Wait…` dialog visit; the empty string was never cleared by
typing into it and never observed to be stored non-empty. The row still works as
a port owner, which is what makes it useful.

### 8. Inactivity timeout and end-of-file handling

Documented: "8. At the Timeout: prompt, type the number of seconds that you want
Telecom to wait without sending or receiving any characters before it closes the
file and ends a transfer." (1991 ref p. 123, and p. 121 in the autolog text).
`Straight ASCII transfer` ends the transfer "when the program sends or receives
an end-of-file character" (1991 ref p. 120), and the second reference states the
character explicitly: "Straight ASCII ends on EOF 1A hex" (pdmman p. 247).

Native: the `Timeout:` box, default 20 in the dialog this campaign used;
`Straight ASCII transfer` checkbox.

Expected observation: with `Straight ASCII`, an in-band `0x1a` ends the transfer
where the inactivity timer would end it 20 seconds later. Observed: not
measurable this campaign — the transfer never reached a writing receiver, so
neither ending was exercised. Telecom 005's stop at the first `0x1a` remains the
only measured instance and was a send-side stream stop, not a close.

### 9. XMODEM initiation, progress and termination

Documented: choosing `Xmodem` requires the other system to use Xmodem too, and
"the other system must also use the Xmodem protocol" (1991 ref p. 120). The
Personal DeskMate reference adds that XMODEM "shows a progress window", that
`Esc` cancels it, and that the pointing device is deactivated during the
transfer (pdmman p. 247).

Native: the `Xmodem` radio next to `ASCII`, in the same dialog.

Expected observation: block framing, sequence numbers, checksum or CRC, ACKs and
the end exchange come from the wire, "never from the menu label" — the campaign
brief's rule, and the reason no protocol variant is named anywhere in this
report. Observed: no XMODEM session was started, because the receive leg it
depends on was never active when a payload arrived (see Phase D of the report).

### 10. Stopping autolog execution without disconnecting

Documented: "When you are using the Autolog option on the File Menu (F2), you
can stop running the file at any time by pressing ESC. If you are already
connected to the host when you cancel the login process, you remain connected.
If you are not yet connected, press ALT+C to display the command screen."
(1991 ref p. 125). The `Wait` timeout dialog's `Stop Auto Log` "tell[s] Telecom
to stop running the autolog file and enter the terminal mode. The terminal screen
appears." (1991 ref p. 120).

Native: `Esc` during autolog execution; the `Wait` timeout's three-way choice.

Expected observation: `Esc` leaves an online session online. Observed: the
`Stop Auto Log` path was used in S1 (B's wait row timed out into the terminal and
the session stayed online); `Esc` itself was not exercised this campaign, and no
claim is made for it.

## Editions and ambiguities

- The 1991 reference documents both routes, `Options` → `Transfer file` (p. 123)
  and the autolog `Commands` → `Transfer` row (p. 120), and the task list names
  them "Transfer a File Manually" and "Transfer a File Automatically"; both reach
  the same dialog. The Personal DeskMate reference describes the receive information window and the `1A` end-of-file
  value that the 1991 text leaves implicit ("an end-of-file character"). The two
  agree; the second is more specific about the wire.
- Only the 1991 text documents the `Command to start transfer` field as a
  receiver-side readiness signal (`p. 120`), and the Personal DeskMate text
  confirms the intent without naming the field. Nothing in either edition says
  what the receiver does if the field is left empty, which is the case this
  laboratory tested most often.
- Neither edition says whether the receive information window must be dismissed
  before data can be written, or whether the manual `Options` → `Transfer file`
  receive differs from the autolog `Transfer` receive row. The 1991 note that the
  ASCII receive "includes an information window that displays the incoming file.
  This window lets you visually verify error messages" (p. 120) is the only
  statement about that window in either text, and it does not describe its
  buttons.

## What the crosswalk changed about the plan

Three documented details were not in any earlier campaign's procedure: the
manual route's menu title and position (row 3), the receive information window's
documented purpose (row 5), and the receiver-side readiness command (row 6). The
campaign used all three and still did not obtain a written destination, which is
why the report separates the documentation from the native result instead of
treating a menu label as a transfer.
