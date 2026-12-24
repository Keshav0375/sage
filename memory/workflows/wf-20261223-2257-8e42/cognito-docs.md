# S-C2: Cognito behaviour, from official AWS docs only (no AWS account; nothing was run)

Access date for every page: 2026-12-23 (via the AWS Knowledge MCP; the pages show no version or last-updated date).

Sources:
- [ATTR] https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-attributes.html
- [ID] https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-id-token.html
- [AT] https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html
- [PTG] https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-lambda-pre-token-generation.html
- [JWT] https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-verifying-a-jwt.html
- [ACU] https://docs.aws.amazon.com/cognito-user-identity-pools/latest/APIReference/API_AdminCreateUser.html
- [UUP] https://docs.aws.amazon.com/cognito-user-identity-pools/latest/APIReference/API_UpdateUserPool.html
- [TS] https://docs.aws.amazon.com/cognito/latest/developerguide/troubleshooting.html

## 1. ID token and custom attributes
- Yes, it can carry them. "The ID token can also contain custom attributes that you define in your user pool. Amazon Cognito writes custom attribute values to the ID token as strings regardless of attribute type." [ID]
- Claim names are `custom:<name>`, so `custom:tenant_id` and `custom:role`. "User pool custom attributes are always prefixed with `custom:`." [ID]
- The app client needs read permission. "By default, any new custom attributes aren't available until you set read and write permissions for them. By default, when you create a new app client, you grant your app read and write permissions for all standard and custom attributes." [ATTR] DOUBT: the two sentences pull against each other for a client that already exists when the attribute is added. Set ReadAttributes explicitly.
- A scope needed for custom claims to appear in the ID token: not found in docs. (The `openid` wording found is about the userInfo endpoint, not the ID token.)
- Security: "When you don't specify `WriteAttributes` for an app client, the app client has write access to all standard and custom attributes. Users can change the value of these attributes for themselves with `UpdateUserAttributes`." [ATTR] Set WriteAttributes to exclude `custom:tenant_id` and `custom:role`, on every app client.

## 2. Access token and custom attributes
- Not by default. The default access-token payload on [AT] lists no `custom:` claim, and [PTG]'s claims table gives the default token type of a `custom:` attribute as ID only: "| `custom:` attribute | ID | Yes | Yes | Yes | `claimsToAddOrOverride` | `claimsToSuppress` | User | All |". A sentence saying outright "access tokens never carry custom attributes": not found in docs.
- What adds claims: a pre token generation Lambda with event V2_0 (or V3_0, which also covers M2M). "In user pools with the Essentials or Plus feature plan, you can generate the version two or `V2_0` trigger event with access token customization" [PTG]. The response goes under `claimsAndScopeOverrideDetails.accessTokenGeneration.claimsToAddOrOverride`. Default is V1_0 (ID token only): "User pools deliver `V1_0` events by default." [PTG]
- Legacy exception: Lite-tier pools that had Advanced security on or before 2024-11-22 also get V1 and V2. [PTG]
- An access-token claim literally named `custom:tenant_id` added by the Lambda: not explicitly confirmed in docs (the table says "Any claim not in the user pool token schema" can be added, but lists `custom:` under ID). DOUBT: test it, or use an unprefixed name such as `tenant_id`.

## 3. Token claims and verification
| | ID token | Access token |
|---|---|---|
| token_use | `id` | `access` |
| audience | `aud` = app client ID | `client_id`; `aud` only with resource binding |
| iss | `https://cognito-idp.<Region>.amazonaws.com/<userPoolId>` | same |

- "ID tokens carry `aud` equal to your app client ID. Access tokens carry `client_id`. An access token that is scoped to an API resource also carries `aud` with the resource." [TS]
- "`aud` The URL of the API that the access token is intended to authorize. Present only if your application requested a resource binding" [AT]
- iss: "The claim has the following format. `https://cognito-idp.<Region>.amazonaws.com/<your user pool ID>`" [ID]. "Your user pool can use an original or updated issuer." [ID][AT] The updated form is `https://issuer-cognito-idp.<region>.amazonaws.com/<userpool_id>` (multi-Region): https://aws.amazon.com/blogs/security/architecting-resilient-authentication-with-amazon-cognito-multi-region-replication/
- Verify: signature, then "Verify that the token hasn't expired", "The `aud` claim in an ID token and the `client_id` claim in an access token must match the app client ID", "The issuer (`iss`) claim must match your user pool", "Check the `token_use` claim", and "Confirm that the token hasn't been revoked" if revocation must be honoured (offline checks cannot see it). [JWT]
- JWKS: "`https://cognito-idp.<Region>.amazonaws.com/<userPoolId>/.well-known/jwks.json`" [JWT]. Cache by `kid`; keys might rotate.
- Algorithm: "User pools use an RS256 cryptographic algorithm, which is an RSA signature with SHA-256." [ID] ID and access tokens are signed with different keys [AT].

## 4. Custom attribute mutability
- Immutable with Mutable=false: "You can only write a value to an immutable attribute when you create a user." [ATTR]
- Admin can set it at AdminCreateUser: the request takes `UserAttributes`, and "For custom attributes, you must prepend the `custom:` prefix to the attribute name." [ACU] Together with the line above this gives yes; no single sentence says "an admin can set an immutable attribute at AdminCreateUser".
- No later change or removal: "You can't remove or change a custom attribute after you add it to your user pool. You can't delete or rename the attribute. You also can't change its data type, mutability, or length constraints." [ATTR]
- Consequence: an immutable `custom:role` can never be changed for a user. Use a mutable attribute (or Cognito groups) for role, and keep it out of WriteAttributes.
- Also: custom attributes cannot be required ("You can't require that users provide a value for the attribute." [ATTR]).

## 5. Same email twice in one pool
### (a) UsernameAttributes = email
- Refused. "The email address or phone number must be unique, and it must not already be in use by another user. It doesn't have to be verified." [ATTR]
- "`SignUp` returns `UsernameExistsException` (`User already exists`, `An account with the given email already exists.`, ...). `AdminCreateUser` returns `User account already exists`." [TS] For AdminCreateUser the error is UsernameExistsException: "This exception is thrown when Amazon Cognito encounters a user name that already exists in the user pool." [ACU]
- The stored username is a generated UUID, not the email.

### (b) AliasAttributes = email
- Usernames may not be email-shaped: "If you select email address as an alias, Amazon Cognito doesn't accept a username that matches a valid email address format." [ATTR]
- The same email can sit on two users, but verified on only one: "the value that you provide can be in a verified state in only one account." [ATTR]
- SignUp with a taken email succeeds: "registration succeeds. However, when a user tries to confirm the account with this email (or phone number) and enters the valid code, Amazon Cognito returns an `AliasExistsException` error." [ATTR]
- "`ConfirmSignUp` with `forceAliasCreation` moves the alias from the previous account to the newly created account, and marks the attribute unverified in the previous account." [ATTR]
- Silent transfer: "If a user verifies an email address or phone number that is already a verified alias on another account, Amazon Cognito transfers the alias to their account ... This transfer doesn't raise an `AliasExistsException`." [ATTR] (VerifyUserAttribute)
- AdminCreateUser: ForceAliasCreation "is used only if the `phone_number_verified` or `email_verified` attribute is set to `True`. Otherwise, it is ignored." With True, the alias migrates to the new user; "If this parameter is set to `False`, the API throws an `AliasExistsException` error if the alias already exists. The default value is `False`." [ACU]
- AdminCreateUser with email_verified not true: ForceAliasCreation is ignored; by the verified-only rule the create should succeed, but that outcome is not stated (not found in docs).

### (c) Distinct usernames, same email, no email alias
- Explicit statement for a pool with neither alias nor username attributes: not found in docs.
- Indirect: the only documented uniqueness rules are for username ("The `username` must be unique within a user pool."), alias values and username attributes [ATTR], so both creates should succeed with no error. DOUBT: inference. Do not rely on Cognito for email uniqueness in such a pool.

## 6. Changing sign-in configuration later
- No. Under "Customizing sign-in attributes": "After you create a user pool, you can't change this setting." [ATTR] The UpdateUserPool request syntax has no `UsernameAttributes` or `AliasAttributes` field [UUP].
