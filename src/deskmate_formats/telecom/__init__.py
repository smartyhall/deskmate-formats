"""Paired-station communications research for DOS DeskMate Telecom.

Everything here is host-side and portable except the thin serial channel in
:mod:`deskmate_formats.telecom.link`, which still speaks only the emulator's
authenticated automation protocol.  Application knowledge stays out of this
package; the scripts under ``tools/telecom_lab`` hold it.
"""
