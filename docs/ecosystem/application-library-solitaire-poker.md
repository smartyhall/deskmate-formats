# Solitaire and Poker for DeskMate

Solitaire and Poker are card games that ran as separate DeskMate applications.
Campaign `application-library-003` copied the verified program files into a
disposable clone, launched both the Klondike solitaire table and the poker
table, and captured their initial working screens. No hand was played to
completion, and no score was saved.

## Identity

| Item | Value |
| --- | --- |
| Product | Solitaire and Poker for DeskMate |
| Publisher | Star Software Systems, Inc. (component copyrights); Tandy Corporation wrapper copyrights |
| Observed release | Release number not printed; component files carry 1991 copyrights |
| Category | Games and recreation |
| Private archive | `DeskMate-Solitaire-Poker/SOL.zip` |
| Archive SHA-256 | `e0ebbb62a7fd9f4549974b6119b72b1e58bf46b7095d0125deb02cf377460b8b` (335,557 bytes) |
| Working media | `sol-disk1.img`, one 720 KiB FAT12 image, 25 members |
| Media SHA-256 | `10850dde92b651a0c1029441920376d9b37ee4cfec3384d37b8390b84a03182f` |
| Architecture | Standalone distribution with bundled DeskMate runtime resources |
| Destination | `C:\SOL` |
| Launchers | `SOL` for Solitaire; Game → Run Poker, or `POKER`, for Poker |
| Baseline | `applib-003-solitaire-20261215` (private, candidate) |
| Stopped disk SHA-256 | `d51964cd1babdbcf08b70801f352fcb6e2e52b2b3cd441e8c991633f05a8df08` |
| Qualification | Manual-copy installation, native launch, partial functional testing, no document |

## Installation

The package carries its own DeskMate runtime resources (`DMCSR.R89`,
`DMGUF.R89`, `DMCSR.CFG`, and video and mouse resources) alongside two
launchers, two `.PDM` modules, help files, and `.ACC` files. No vendor
installer is present in the archive. The campaign copied all 25 members
(540,699 bytes) from the rebuilt media into `C:\SOL` and ran the launchers from
that directory. This is a manual file copy, not a vendor-installer
qualification.

## Native session

Starting `SOL` from `C:\SOL` reached the Board of the Klondike game with a
dealt layout, four stock or foundation piles, seven tableau piles, a score line,
and the guest date November 14, 1992. The menu bar carries File, Game, Plays,
and Options. `F2` opened the Game menu, which lists Deal, Klondike, Golf,
Pyramid, Demo, Run Poker, and Exit. Selecting Run Poker launched a separate
poker table.

The Poker table showed five face-up cards, a payout table at the left, a
bankroll of `$20`, a bet of `$5`, and the prompt `Select cards to hold`. The
session stopped there. It did not choose cards, resolve the hand, or verify
persaved scores or options.

The shared menu convention held: a function-key menu accelerator, a mnemonic
letter or pointer selection, and Enter to run the highlighted item. The
extended arrow scancodes later needed in the Backup Pro installer were not
required in this session.

## Working screens

The published figures show the Klondike deal, the open Game menu including Run
Poker, and the initial five-card poker hand with the bankroll and bet display.

## Limitations

- No vendor installer is present; the installation is a manual file copy.
- No card was held, no hand was completed, and no score or configuration file
  was checked for persistence.
- Only Solitaire and Poker were launched; the Golf, Pyramid, and Demo menu
  entries were not entered.
- The release number is not established; the registry records the observed
  component copyright year as the release basis.

## Research opportunities

- Compare solitaire score and option storage between this standalone package
  and later card games or DeskMate configurations.
- Examine how the small `.ACC` files relate to the `.PDM` modules and whether
  the package integrates with a Desktop menu.
- Compare card graphics and help files with other Star Software Systems ports.

## Sources

- Private TVDog mirror, `DeskMate-Solitaire-Poker/SOL.zip`, SHA-256 as recorded
  above.
- Native Solitaire and Poker screens and menus, observed in the campaign
  session recorded in [application library 003 evidence](../evidence/application-library-003/README.md)
  and [registry](application-library-registry.json).
- Publisher and copyright attribution from the installed component files and
  the [ecosystem catalog](README.md); developer relationships remain a research
  question.
