package helm_test

import (
	"crypto/x509"
	"encoding/base64"
	"encoding/pem"
	"os/exec"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"k8s.io/apimachinery/pkg/apis/meta/v1/unstructured"
)

func TestKafkaClientTLSSecret(t *testing.T) {
	t.Run("helm signs broker and client with one CA", func(t *testing.T) {
		resources := resourcesByName(t, renderKafkaChart(t, "global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true",
			"global.tls.generateCerts.certProvider=helm"))
		broker := secretData(t, resources["Secret/broker-tls-secret"])
		clientData := secretData(t, resources["Secret/"+clientTLSSecret])
		assert.Equal(t, broker["ca.crt"], clientData["ca.crt"])

		roots := x509.NewCertPool()
		roots.AddCert(parseCertificate(t, broker["ca.crt"]))
		clientCert := parseCertificate(t, clientData["tls.crt"])
		assert.Empty(t, clientCert.DNSNames)
		assert.Empty(t, clientCert.IPAddresses)
		_, err := clientCert.Verify(x509.VerifyOptions{Roots: roots, KeyUsages: []x509.ExtKeyUsage{x509.ExtKeyUsageClientAuth}})
		require.NoError(t, err)
		assert.NotEmpty(t, clientData["tls.key"])
		assert.Nil(t, resources["Certificate/broker-client-tls-certificate"])
	})
	t.Run("ClusterIssuer issues client certificate", func(t *testing.T) {
		resources := resourcesByName(t, renderKafkaChart(t, "global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true",
			"global.tls.generateCerts.clusterIssuerName=ca-issuer"))
		certificate := resources["Certificate/broker-client-tls-certificate"]
		require.NotNil(t, certificate)
		spec, _, err := unstructured.NestedMap(certificate.Object, "spec")
		require.NoError(t, err)
		assert.Equal(t, clientTLSSecret, spec["secretName"])
		assert.Equal(t, map[string]any{"name": "ca-issuer", "kind": "ClusterIssuer", "group": "cert-manager.io"}, spec["issuerRef"])
		assert.NotContains(t, spec, "dnsNames")
		assert.Nil(t, resources["Secret/"+clientTLSSecret])
	})
	for name, settings := range map[string][]string{
		"two-way SSL disabled": {"global.tls.enabled=true", "global.tls.generateCerts.certProvider=helm"},
		"self-signed Issuer":   {"global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true"},
		"user certificates": {"global.tls.enabled=true", "kafka.tls.enableTwoWaySsl=true",
			"global.tls.generateCerts.enabled=false", "global.tls.generateCerts.certProvider=helm",
			"kafka.tls.certificates.crt=Y3J0", "kafka.tls.certificates.key=a2V5", "kafka.tls.certificates.ca=Y2E="},
		"TLS disabled": {"kafka.tls.enableTwoWaySsl=true", "global.tls.generateCerts.certProvider=helm"},
	} {
		t.Run(name+" has no client certificate", func(t *testing.T) {
			resources := resourcesByName(t, renderKafkaChart(t, settings...))
			assert.Nil(t, resources["Secret/"+clientTLSSecret])
			assert.Nil(t, resources["Certificate/broker-client-tls-certificate"])
		})
	}
}

func renderKafkaChart(t *testing.T, settings ...string) []byte {
	t.Helper()
	args := []string{"template", "kafka-test", "../kafka", "--namespace", brokerNamespace, "--set", "global.name=broker"}
	for _, setting := range settings {
		args = append(args, "--set", setting)
	}
	out, err := exec.CommandContext(t.Context(), helmBinary(t), args...).CombinedOutput()
	require.NoError(t, err, "%s", out)
	return out
}

func resourcesByName(t *testing.T, out []byte) map[string]*unstructured.Unstructured {
	t.Helper()
	byName := map[string]*unstructured.Unstructured{}
	for _, resource := range parseResources(t, out) {
		byName[resource.GetKind()+"/"+resource.GetName()] = resource
	}
	return byName
}

func secretData(t *testing.T, secret *unstructured.Unstructured) map[string]string {
	t.Helper()
	require.NotNil(t, secret)
	assert.Equal(t, "kubernetes.io/tls", secret.Object["type"])
	data, _, err := unstructured.NestedStringMap(secret.Object, "data")
	require.NoError(t, err)
	return data
}

func parseCertificate(t *testing.T, encoded string) *x509.Certificate {
	t.Helper()
	raw, err := base64.StdEncoding.DecodeString(encoded)
	require.NoError(t, err)
	block, _ := pem.Decode(raw)
	require.NotNil(t, block)
	certificate, err := x509.ParseCertificate(block.Bytes)
	require.NoError(t, err)
	return certificate
}
