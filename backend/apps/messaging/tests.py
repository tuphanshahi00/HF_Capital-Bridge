from django.test import SimpleTestCase

from .contact_filter import find_contact


class ContactFilterTests(SimpleTestCase):
    def test_blocks(self):
        for text in ("ram@gmail.com", "ram (at) xyz (dot) com", "call 98-4123-4567", "९८४१२३४५६७",
                     "nine eight four one two three four five", "find me on Insta", "@ram_07", "mysite . com.np", "Rs 9841234567"):
            self.assertIsNotNone(find_contact(text), text)

    def test_allows(self):
        for text in ("We need Rs 500000 by 2027-03-15.", "Goal is 5,00,000 for 2 years", "I can invest 20% at the start.", "Done. In the next phase we hire one person."):
            self.assertIsNone(find_contact(text), text)
