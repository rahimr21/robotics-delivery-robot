# SSH keys for the Pi

The Pi only lets in laptops whose public key is in this folder. Public keys
are safe to share (the private key never leaves your laptop).

To add yours, on your own laptop:

```bash
ls ~/.ssh/*.pub || ssh-keygen -t ed25519
```

Copy the .pub file it shows into this folder as yourname.pub, push it, and
have someone who already has access run ./setup_pi.sh once.
