For production, the college AWS team should add the AWS RDS CA bundle for its
chosen region here as `rds-ca-bundle.pem`. Obtain it directly from the official
AWS RDS certificate documentation, verify its origin, and rebuild the image.
Do not put database usernames, passwords or private keys here.
