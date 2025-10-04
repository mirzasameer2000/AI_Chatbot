from django.template.loader import render_to_string


def render_auto_reply(ticket, reply_text):
    return render_to_string("auto_reply.html", {"ticket": ticket, "reply_text": reply_text})