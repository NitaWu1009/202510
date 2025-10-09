DONGLE_OPTION_DATA_TEMPLATE = {
    "rp": {
        "name": "acs",
    },
    "challenge": "",
    "pubKeyCredParams": [
        {
            "type": "public-key",
            "alg": -8,
        },
        {
            "type": "public-key",
            "alg": -7,
        },
        {
            "type": "public-key",
            "alg": -257,
        },
    ],
    "timeout": 60000,
    "excludeCredentials": [],
    "authenticatorSelection": {
        "residentKey": "required",
        "requireResidentKey": False,
        "userVerification": "required",
    },
    "authenticatorAttachment": "cross-platform",
    "attestation": "none",
    "hints": [],
    "extensions": {
        "credProps": True,
    },
}
