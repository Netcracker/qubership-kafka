# Tasks

## 1. Specs

- [x] 1.1 Sync the seven `security` specs into `openspec/specs/`. Verify `openspec validate document-security --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `security/acl/acl_tests.robot` → capability `security/authorization`: `KAFKA-TC-0001` `allow-and-deny-acls/allow-all-grants-produce-and-consume`; `KAFKA-TC-0002` `allow-and-deny-acls/deny-read-blocks-consuming-but-not-producing`; `KAFKA-TC-0003` `host-restricted-acls/deny-by-host-applies-only-to-that-host` and `acl-authorization-enabled-by-default/super-user-ignores-acls`.
- [x] 2.2 `security/password_change/password_change.robot` → capability `security/password-change`: `KAFKA-TC-0028` `credential-change-is-applied-automatically/new-client-password-works-and-the-old-one-is-rejected`.
- [x] 2.3 `security/tls_tests.robot` → capability `security/tls`: `KAFKA-TC-0057` `encrypted-client-connections/tls-client-connects-on-9092` and `tls-for-zookeeper-and-service-apis/brokers-connect-to-a-tls-only-zookeeper`; `KAFKA-TC-0058`, `KAFKA-TC-0059` `tls-for-zookeeper-and-service-apis/disaster-recovery-api-over-https`; `KAFKA-TC-0060` `certificate-sources/existing-installation-is-switched-to-tls`.
- [x] 2.4 Move `KAFKA-TC-0025` to `security/hardening_tests.robot` (capability `security/hardening`, domain tag `security`) and tag it `restricted-security-context/deployed-containers-pass-the-hardening-check`.

## 3. Resolve differences

- [ ] 3.1 Correct `docs/public/security/kafka.md`: authorization is enabled by default by the `kafka` chart; name the chart parameters next to the container variables.
- [ ] 3.2 State in `docs/public/security/authorization.md` that the client user is a super user.

## 4. Cover scenarios without tests

- [ ] 4.1 Automated tests for `authentication/sasl-authentication-by-default` (wrong password, unknown username, plaintext client), `authentication/deployment-scram-users/deployment-credentials-authenticate` and `authorization/acl-authorization-enabled-by-default/principal-without-acls-is-denied`.
- [ ] 4.2 Automated tests for `users` (pre-created and generated secret, wrong username, missing secret, namespace-admin prefix, admin role, unknown role, watched secret change, deletion) when `kafkaUserConfigurator` is enabled in the test environment; skip otherwise.
- [ ] 4.3 Automated tests for `audit-logging/default-security-events` (read broker log after a failed login, a denied request and an ACL change) and `audit-logging/cef-audit-log/no-cef-entries-by-default`.
- [ ] 4.4 Automated test for `authorization/allow-and-deny-acls/removed-acl-takes-effect-without-a-restart` (extend `KAFKA-TC-0001`).
- [ ] 4.5 `helm template` checks for `hardening/platform-user-and-group/kubernetes-pods-run-as-1000` and `hardening/additional-security-context-values/extra-values-reach-the-pod-security-context`.
- [ ] 4.6 Pipeline or manual test cases for the redeploy scenarios: `authentication-can-be-disabled`, `oauth-bearer-tokens` (including unknown key and expired token), `zookeeper-authentication`, `zookeeper-znode-acls/open-znodes-stay-unrestricted`, `tls/encrypted-client-connections/client-that-does-not-trust-the-ca-is-refused`, `tls/certificate-sources/certificates-from-a-pre-created-secret`, `tls/incomplete-certificate-material-fails-the-broker`, `non-encrypted-access-port`, `mutual-tls` (both scenarios), `trusted-certificates`, `certificate-renewal`, `password-change/restart-strategy`, `password-change/credentials-propagate-to-the-supplementary-services`, `password-change/credential-change-is-applied-automatically/secret-edit-alone-does-nothing-when-auto-restart-is-off`, `cef-audit-log`, `authorization-disabled`.
- [ ] 4.7 Fix the Cruise Control container so it meets `hardening/restricted-security-context`, then remove the `CH4` exclusion from `hardening_tests.robot` and the known issue from `security/hardening` and `availability/cluster-rebalancing`.
