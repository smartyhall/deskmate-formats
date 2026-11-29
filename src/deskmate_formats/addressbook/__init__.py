"""Conservative DeskMate 3.05 Address Book codecs."""
from .personal import Contact, ContactRecord, AddressBook, parse_bytes, parse_file
from .writer import create_contact, write_new
from .multicontact import Book, append_contact, delete_contact, update_field

__all__ = ['Contact', 'ContactRecord', 'AddressBook', 'parse_bytes', 'parse_file',
           'create_contact', 'write_new', 'Book', 'append_contact', 'delete_contact',
           'update_field']
