package helm_test

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/apis/meta/v1/unstructured"
	"k8s.io/apimachinery/pkg/util/yaml"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/envtest"
)

const (
	brokerNamespace = "test-kafka"
	maasNamespace   = "test-maas"
	maasSecret      = "broker-maas-secret"
	clientTLSSecret = "broker-client-tls-secret"
	maasAddress     = "MAAS_INTERNAL_ADDRESS=http://maas-service." + maasNamespace + ":8080"
)

type registrationCase struct {
	name      string
	settings  []string
	protocol  string
	mechanism string
	servers   []any
	ca        string
	adminCert  bool
	clientCert string
	creds      map[string]string
}

func TestMaaSRegistrationHelm(t *testing.T) {
	kube := maasCRDClient(t)

	t.Run("crd missing", func(t *testing.T) {
		assertNoKafkaInstance(t, parseResources(t, renderOKWithoutCRD(t, installedSettings()...)))
	})
	t.Run("disabled", func(t *testing.T) {
		assertNoKafkaInstance(t, parseResources(t, renderOK(t, append(installedSettings(), "maasOperator.enabled=false")...)))
	})
	t.Run("no maas address", func(t *testing.T) {
		assertNoKafkaInstance(t, parseResources(t, renderOK(t)))
	})
	t.Run("external SASL_SSL with PLAIN is not supported by the CRD", func(t *testing.T) {
		assertNoKafkaInstance(t, parseResources(t, renderOK(t, append(externalSettings(),
			"global.externalKafka.username=ext-user", "global.externalKafka.password=ext-password",
			"global.externalKafka.saslMechanism=PLAIN",
			"global.externalKafka.enableSsl=true", "global.externalKafka.sslSecretName=ext-ca")...)))
	})

	installedServers := []any{"broker." + brokerNamespace + ":9092"}
	installedCreds := map[string]string{
		"admin-username": "cmdb-admin", "admin-password": "cmdb-admin-password",
		"client-username": "cmdb-client", "client-password": "cmdb-client-password",
	}
	externalServers := []any{"ext-1:9093", "ext-2:9093"}
	externalCreds := map[string]string{
		"admin-username": "ext-user", "admin-password": "ext-password",
		"client-username": "ext-user", "client-password": "ext-password",
	}
	var cases []registrationCase
	for _, tt := range []struct {
		sasl, tls bool
		protocol  string
	}{
		{protocol: "PLAINTEXT"},
		{protocol: "SASL_PLAINTEXT", sasl: true},
		{protocol: "SSL", tls: true},
		{protocol: "SASL_SSL", sasl: true, tls: true},
	} {
		c := registrationCase{
			name:     "installed " + tt.protocol,
			protocol: tt.protocol,
			servers:  installedServers,
			settings: append(installedSettings(),
				fmt.Sprintf("global.secrets.kafka.disableSecurity=%t", !tt.sasl),
				fmt.Sprintf("global.tls.enabled=%t", tt.tls),
			),
		}
		if tt.sasl {
			c.mechanism, c.creds = "SCRAM", installedCreds
		}
		if tt.tls {
			c.ca = "broker-tls-secret"
		}
		cases = append(cases, c)
	}
	cases = append(cases,
		registrationCase{
			name: "external SASL_PLAINTEXT with PLAIN",
			settings: append(externalSettings(),
				"global.externalKafka.username=ext-user", "global.externalKafka.password=ext-password",
				"global.externalKafka.saslMechanism=PLAIN"),
			protocol: "SASL_PLAINTEXT", mechanism: "PLAIN", servers: externalServers, creds: externalCreds,
		},
		registrationCase{
			name: "external SASL_SSL with default SCRAM",
			settings: append(externalSettings(),
				"global.externalKafka.username=ext-user", "global.externalKafka.password=ext-password",
				"global.externalKafka.enableSsl=true", "global.externalKafka.sslSecretName=ext-ca"),
			protocol: "SASL_SSL", mechanism: "SCRAM", servers: externalServers, ca: "ext-ca", creds: externalCreds,
		},
		registrationCase{
			name: "external SSL without username",
			settings: append(externalSettings(),
				"global.externalKafka.enableSsl=true", "global.externalKafka.sslSecretName=ext-ca"),
			protocol: "SSL", servers: externalServers, ca: "ext-ca",
		},
		registrationCase{
			name: "installed SASL_SSL with two-way SSL and Helm-generated client certificate",
			settings: append(installedSettings(), "global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true",
				"global.tls.generateCerts.certProvider=helm"),
			protocol: "SASL_SSL", mechanism: "SCRAM", servers: installedServers, ca: "broker-tls-secret",
			adminCert: true, clientCert: clientTLSSecret, creds: installedCreds,
		},
		registrationCase{
			name: "installed SASL_SSL without two-way SSL has no certificates",
			settings: append(installedSettings(), "global.tls.enabled=true",
				"global.tls.generateCerts.certProvider=helm"),
			protocol: "SASL_SSL", mechanism: "SCRAM", servers: installedServers, ca: "broker-tls-secret",
			creds: installedCreds,
		},
		registrationCase{
			name: "installed SSL with two-way SSL and ClusterIssuer client certificate",
			settings: append(installedSettings(), "global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true",
				"global.secrets.kafka.disableSecurity=true", "global.tls.generateCerts.clusterIssuerName=ca-issuer"),
			protocol: "SSL", servers: installedServers, ca: "broker-tls-secret",
			adminCert: true, clientCert: clientTLSSecret,
		},
		registrationCase{
			name: "installed SASL_SSL with two-way SSL and user certificates has no certificates",
			settings: append(installedSettings(), "global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true",
				"global.tls.generateCerts.enabled=false", "kafka.tls.secretName=user-tls",
				"backupDaemon.tls.enabled=false", "global.disasterRecovery.tls.enabled=false"),
			protocol: "SASL_SSL", mechanism: "SCRAM", servers: installedServers, ca: "user-tls",
			creds: installedCreds,
		},
		registrationCase{
			name: "external SASL_SSL with CMDB credentials only",
			settings: append(externalSettings(),
				"global.cloudIntegrationEnabled=true",
				"INFRA_KAFKA_ADMIN_USERNAME=cmdb-admin", "INFRA_KAFKA_ADMIN_PASSWORD=cmdb-admin-password",
				"INFRA_KAFKA_CLIENT_USERNAME=cmdb-client", "INFRA_KAFKA_CLIENT_PASSWORD=cmdb-client-password",
				"global.externalKafka.enableSsl=true", "global.externalKafka.sslSecretName=ext-ca"),
			protocol: "SASL_SSL", mechanism: "SCRAM", servers: externalServers, ca: "ext-ca", creds: installedCreds,
		},
	)

	for _, tt := range cases {
		t.Run(tt.name, func(t *testing.T) {
			resources := parseResources(t, renderOK(t, tt.settings...))
			byName := map[string]*unstructured.Unstructured{}
			for _, resource := range resources {
				byName[resource.GetKind()+"/"+resource.GetName()] = resource
			}
			mainCR := byName["KafkaInstance/"+brokerNamespace]
			require.NotNil(t, mainCR)
			require.Equal(t, "maas.netcracker.com/v1", mainCR.GetAPIVersion())
			require.Equal(t, brokerNamespace, mainCR.GetNamespace())
			spec, _, err := unstructured.NestedMap(mainCR.Object, "spec")
			require.NoError(t, err)

			address := map[string]any{"protocol": tt.protocol, "bootstrapServers": tt.servers}
			admin, clientCredential := map[string]any{}, map[string]any{}
			var refs []any
			if tt.mechanism != "" {
				address["saslMechanism"] = tt.mechanism
				refs = append(refs, maasSecret)
				admin["credentialsSecretRef"] = map[string]any{"name": maasSecret}
				clientCredential["credentialsSecretRef"] = map[string]any{"name": maasSecret}
				secret := byName["Secret/"+maasSecret]
				require.NotNil(t, secret)
				got, _, err := unstructured.NestedStringMap(secret.Object, "stringData")
				require.NoError(t, err)
				assert.Equal(t, tt.creds, got)
			} else {
				assert.Nil(t, byName["Secret/"+maasSecret])
			}
			if tt.ca != "" {
				refs = append(refs, tt.ca)
				address["caCertSecretRef"] = map[string]any{"name": tt.ca}
			}
			if tt.adminCert {
				admin["clientCertSecretRef"] = map[string]any{"name": tt.ca}
			}
			if tt.clientCert != "" {
				refs = append(refs, tt.clientCert)
				clientCredential["clientCertSecretRef"] = map[string]any{"name": tt.clientCert}
			}
			credentials := map[string]any{"admin": admin, "client": clientCredential}
			assert.Equal(t, map[string]any{"operatorNamespace": maasNamespace, "address": address, "credentials": credentials}, spec)
			assertMaaSRBAC(t, byName, refs)
			if kube != nil {
				require.NoError(t, kube.Create(t.Context(), mainCR, client.DryRunAll))
			}
		})
	}
	t.Run("explicit namespace", func(t *testing.T) {
		resources := parseResources(t, renderOK(t, append(installedSettings(), "maasOperator.namespace=other-maas")...))
		mainCR := findKind(t, resources, "KafkaInstance")
		got, _, err := unstructured.NestedString(mainCR.Object, "spec", "operatorNamespace")
		require.NoError(t, err)
		assert.Equal(t, "other-maas", got)
	})
}

func installedSettings() []string {
	return []string{
		maasAddress,
		"global.cloudIntegrationEnabled=true",
		"INFRA_KAFKA_ADMIN_USERNAME=cmdb-admin",
		"INFRA_KAFKA_ADMIN_PASSWORD=cmdb-admin-password",
		"INFRA_KAFKA_CLIENT_USERNAME=cmdb-client",
		"INFRA_KAFKA_CLIENT_PASSWORD=cmdb-client-password",
		"global.secrets.kafka.adminUsername=helm-admin",
		"global.secrets.kafka.adminPassword=helm-admin-password",
		"global.secrets.kafka.clientUsername=helm-client",
		"global.secrets.kafka.clientPassword=helm-client-password",
	}
}

func externalSettings() []string {
	return []string{
		maasAddress,
		"kafka.install=false",
		"global.externalKafka.enabled=true",
		`global.externalKafka.bootstrapServers=ext-1:9093\, ext-2:9093`,
	}
}

func templateArgs(settings []string) []string {
	args := []string{"template", "kafka-test", "../kafka-service", "--namespace", brokerNamespace,
		"--set", "global.name=broker"}
	for _, setting := range settings {
		args = append(args, "--set", setting)
	}
	return args
}

func helmBinary(t *testing.T) string {
	t.Helper()
	helm, err := exec.LookPath("helm")
	if err != nil {
		t.Skip("Helm is not installed")
	}
	return helm
}

func renderOK(t *testing.T, settings ...string) []byte {
	t.Helper()
	args := append(templateArgs(settings), "--api-versions", "maas.netcracker.com/v1/KafkaInstance")
	out, err := exec.CommandContext(t.Context(), helmBinary(t), args...).CombinedOutput()
	require.NoError(t, err, "%s", out)
	return out
}

func renderOKWithoutCRD(t *testing.T, settings ...string) []byte {
	t.Helper()
	out, err := exec.CommandContext(t.Context(), helmBinary(t), templateArgs(settings)...).CombinedOutput()
	require.NoError(t, err, "%s", out)
	return out
}

func parseResources(t *testing.T, out []byte) []*unstructured.Unstructured {
	t.Helper()
	var resources []*unstructured.Unstructured
	decoder := yaml.NewYAMLOrJSONDecoder(bytes.NewReader(out), 4096)
	for {
		resource := &unstructured.Unstructured{}
		err := decoder.Decode(resource)
		if errors.Is(err, io.EOF) {
			return resources
		}
		require.NoError(t, err)
		if resource.GetKind() != "" {
			resources = append(resources, resource)
		}
	}
}

func assertNoKafkaInstance(t *testing.T, resources []*unstructured.Unstructured) {
	t.Helper()
	for _, resource := range resources {
		assert.NotEqual(t, "KafkaInstance", resource.GetKind())
		assert.NotEqual(t, "broker-maas", resource.GetName())
		assert.NotEqual(t, maasSecret, resource.GetName())
	}
}

func findKind(t *testing.T, resources []*unstructured.Unstructured, kind string) *unstructured.Unstructured {
	t.Helper()
	for _, resource := range resources {
		if resource.GetKind() == kind {
			return resource
		}
	}
	require.Failf(t, "missing resource", "kind %s", kind)
	return nil
}

func assertMaaSRBAC(t *testing.T, resources map[string]*unstructured.Unstructured, refs []any) {
	t.Helper()
	role, binding := resources["Role/broker-maas"], resources["RoleBinding/broker-maas"]
	if len(refs) == 0 {
		assert.Nil(t, role)
		assert.Nil(t, binding)
		return
	}
	require.NotNil(t, role)
	require.NotNil(t, binding)
	assert.Equal(t, brokerNamespace, role.GetNamespace())
	assert.Equal(t, brokerNamespace, binding.GetNamespace())
	assert.Equal(t, []any{map[string]any{
		"apiGroups": []any{""}, "resources": []any{"secrets"}, "resourceNames": refs, "verbs": []any{"get"},
	}}, role.Object["rules"])
	assert.Equal(t, map[string]any{
		"apiGroup": "rbac.authorization.k8s.io", "kind": "Role", "name": role.GetName(),
	}, binding.Object["roleRef"])
	assert.Equal(t, []any{map[string]any{
		"kind": "ServiceAccount", "name": "maas-service", "namespace": maasNamespace,
	}}, binding.Object["subjects"])
}

// Set MAAS_CRD_DIR and KUBEBUILDER_ASSETS to also run Kubernetes server-side validation.
func maasCRDClient(t *testing.T) client.Client {
	t.Helper()
	crdDir := os.Getenv("MAAS_CRD_DIR")
	if crdDir == "" {
		t.Log("MAAS_CRD_DIR not set; running Helm assertions only")
		return nil
	}
	env := &envtest.Environment{CRDDirectoryPaths: []string{crdDir}, ErrorIfCRDPathMissing: true}
	cfg, err := env.Start()
	require.NoError(t, err)
	t.Cleanup(func() { assert.NoError(t, env.Stop()) })
	kube, err := client.New(cfg, client.Options{})
	require.NoError(t, err)
	require.NoError(t, kube.Create(context.Background(), &corev1.Namespace{ObjectMeta: metav1.ObjectMeta{Name: brokerNamespace}}))
	return kube
}
