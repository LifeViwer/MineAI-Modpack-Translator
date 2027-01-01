import os
import re


def get_mod_name(filepath: str) -> str:
    base = os.path.basename(filepath).removesuffix('.jar')
    base = re.split(r'[-_ +](?:mc[-_]?)?v?\d+(?=[._+\-]|$)', base, 1, re.I)[0]
    base = re.sub(r'[-_ +](?:neoforge|forge|fabric|quilt)$', '', base, flags=re.I)
    base = base.replace('_', ' ')
    return base.title() if base.islower() else base
