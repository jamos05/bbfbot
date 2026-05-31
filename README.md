# bbfbot

Discord bot for the Brother's Breaking Free server. Manages access for users to different channels.

The bbfbot.service file is so it can be used with systemd on a linux machine.

# Linux setup instructions (incomplete)

1. git clone <url>
1. cd bbfbot
1. Set up the server key you can get from discord.
    * echo 'prod = "reallylongkeyhash12345"' > server\_keys.py
1. Set up a Python virtualenv and install pip dependencies (e.g. discord.py)
    1. python -m venv .venv
    1. source .venv/bin/activate
    1. pip install -r requirements.txt
1. Set up systemctl service
    1. mkdir -p ~/.config/systemd/user
    1. ln -s $PWD/bbfbot.service ~/.config/systemd/user/bbfbot.service
    1. systemctl --user enable bbfbot
    1. loginctl enable-linger $USERNAME
