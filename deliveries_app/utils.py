import re


def normalize_phone_number(phone_number):

    phone_number = re.sub(
        r"\D",
        "",
        phone_number
    )

    if phone_number.startswith("0"):

        phone_number = (
            "254" +
            phone_number[1:]
        )

    elif phone_number.startswith("7"):

        phone_number = (
            "254" +
            phone_number
        )

    elif phone_number.startswith("254"):

        pass

    else:

        raise ValueError(
            "Invalid Kenyan phone number."
        )

    return "+" + phone_number