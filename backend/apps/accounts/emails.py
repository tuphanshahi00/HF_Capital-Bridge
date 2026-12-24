"""Account email content: plain text plus a table-based HTML version that renders in Gmail, Outlook and mobile clients."""
from __future__ import annotations

from html import escape

BRAND = "#1E4D3B"


def _shell(*, preheader: str, title: str, body_html: str, footer: str) -> str:
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title></head>
<body style="margin:0;padding:0;background:#F3F5F2;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;">{escape(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F3F5F2;padding:28px 12px;">
<tr><td align="center">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:520px;background:#FFFFFF;border:1px solid #E3E7E3;border-radius:16px;">
<tr><td style="padding:26px 32px 8px;font-family:Arial,Helvetica,sans-serif;font-size:18px;font-weight:700;letter-spacing:.04em;color:{BRAND};">CAPITAL BRIDGE</td></tr>
<tr><td style="padding:4px 32px 30px;font-family:Arial,Helvetica,sans-serif;color:#141715;font-size:15px;line-height:1.6;">{body_html}</td></tr>
<tr><td style="padding:18px 32px 24px;border-top:1px solid #ECEEEB;font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.55;color:#6F7772;">{footer}</td></tr>
</table>
<p style="font-family:Arial,Helvetica,sans-serif;font-size:11px;color:#8A928D;margin:14px 0 0;">Capital Bridge · Crowdfunding for Nepal</p>
</td></tr></table></body></html>"""


def verification_email(*, code: str, name: str, minutes: int = 10) -> tuple[str, str, str]:
    greeting = f"Hi {name}," if name else "Hi,"
    subject = f"{code} is your Capital Bridge verification code"
    text = (
        f"{greeting}\n\n"
        f"Your Capital Bridge verification code is: {code}\n\n"
        f"It expires in {minutes} minutes and works once. Enter it on the verification page to finish creating your account.\n\n"
        "Capital Bridge will never ask for this code by phone, chat or email. "
        "If you did not create an account, ignore this message and nothing will happen."
    )
    spaced = "&nbsp;".join(escape(c) for c in code)
    body = (
        f'<p style="margin:12px 0 4px;font-size:20px;font-weight:700;">Verify your email</p>'
        f'<p style="margin:0 0 18px;color:#5C645F;">{escape(greeting)} enter this code to finish creating your account.</p>'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="background:#E7F2EC;border-radius:12px;padding:18px 8px;'
        f'font-family:Consolas,Menlo,monospace;font-size:34px;font-weight:700;letter-spacing:6px;color:{BRAND};">{spaced}</td></tr></table>'
        f'<p style="margin:18px 0 0;color:#5C645F;">This code expires in <b>{minutes} minutes</b> and can be used once.</p>'
    )
    footer = ("Capital Bridge will never ask you for this code by phone, chat or email. "
              "If you didn't create an account, you can safely ignore this message.")
    return subject, text, _shell(preheader=f"Your code is {code}. It expires in {minutes} minutes.", title=subject, body_html=body, footer=footer)


def password_reset_email(*, url: str, minutes: int = 60) -> tuple[str, str, str]:
    subject = "Reset your Capital Bridge password"
    text = (
        "We received a request to reset your Capital Bridge password.\n\n"
        f"Choose a new password using this link (valid for {minutes} minutes, one use):\n{url}\n\n"
        "If you did not request this, ignore this email; your password stays the same."
    )
    body = (
        '<p style="margin:12px 0 4px;font-size:20px;font-weight:700;">Reset your password</p>'
        f'<p style="margin:0 0 20px;color:#5C645F;">Use the button below to choose a new password. The link is valid for {minutes} minutes and works once.</p>'
        f'<table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:{BRAND};border-radius:999px;">'
        f'<a href="{escape(url, quote=True)}" style="display:inline-block;padding:13px 26px;font-family:Arial,Helvetica,sans-serif;font-size:15px;font-weight:700;color:#FFFFFF;text-decoration:none;">Choose a new password</a></td></tr></table>'
        f'<p style="margin:18px 0 0;font-size:12px;color:#6F7772;word-break:break-all;">Button not working? Paste this link into your browser:<br>{escape(url)}</p>'
    )
    footer = "If you didn't request a password reset, you can ignore this email. Your password won't change."
    return subject, text, _shell(preheader="Choose a new password for your Capital Bridge account.", title=subject, body_html=body, footer=footer)
