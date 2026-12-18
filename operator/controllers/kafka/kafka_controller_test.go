// Copyright 2024-2025 NetCracker Technology Corporation
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

package kafka

import (
	"context"
	"errors"
	"strings"
	"testing"

	kafka "github.com/Netcracker/qubership-kafka/operator/api/v1"
	"github.com/Netcracker/qubership-kafka/operator/controllers"
	corev1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/api/resource"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/types"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client/fake"
	"sigs.k8s.io/controller-runtime/pkg/reconcile"
)

const (
	testKafkaName      = "kafka"
	testKafkaNamespace = "kafka"
)

func newTestScheme(t *testing.T) *runtime.Scheme {
	t.Helper()
	scheme := runtime.NewScheme()
	if err := corev1.AddToScheme(scheme); err != nil {
		t.Fatal(err)
	}
	if err := kafka.AddToScheme(scheme); err != nil {
		t.Fatal(err)
	}
	return scheme
}

func testPVC(name, size string, annotated bool) *corev1.PersistentVolumeClaim {
	pvc := &corev1.PersistentVolumeClaim{
		ObjectMeta: metav1.ObjectMeta{
			Name:      name,
			Namespace: testKafkaNamespace,
		},
		Spec: corev1.PersistentVolumeClaimSpec{
			Resources: corev1.VolumeResourceRequirements{
				Requests: corev1.ResourceList{corev1.ResourceStorage: resource.MustParse(size)},
			},
		},
	}
	if annotated {
		pvc.Annotations = map[string]string{"pvc-changed-by-job-from": "1Gi"}
	}
	return pvc
}

func TestEnsureResizeJobDeployed(t *testing.T) {
	tests := []struct {
		name          string
		replicas      int
		storageSize   string
		migrationSize string
		pvcs          []*corev1.PersistentVolumeClaim
		wantErr       string
	}{
		{
			name:          "matching broker and kraft controller quantities",
			replicas:      2,
			storageSize:   "2Gi",
			migrationSize: "2Gi",
			pvcs: []*corev1.PersistentVolumeClaim{
				testPVC("pvc-kafka-1", "2Gi", true),
				testPVC("pvc-kafka-2", "2048Mi", true),
				testPVC("pvc-kafka-kraft-controller", "2Gi", true),
			},
		},
		{
			name:          "second broker size differs from deploy size",
			replicas:      2,
			storageSize:   "2Gi",
			migrationSize: "2Gi",
			pvcs: []*corev1.PersistentVolumeClaim{
				testPVC("pvc-kafka-1", "2Gi", true),
				testPVC("pvc-kafka-2", "1Gi", true),
				testPVC("pvc-kafka-kraft-controller", "2Gi", true),
			},
			wantErr: "PVC pvc-kafka-2 size after resize job is 1Gi but deploy parameter is 2Gi",
		},
		{
			name:          "kraft controller size differs from migration controller deploy size",
			replicas:      1,
			storageSize:   "2Gi",
			migrationSize: "1Gi",
			pvcs: []*corev1.PersistentVolumeClaim{
				testPVC("pvc-kafka-1", "2Gi", true),
				testPVC("pvc-kafka-kraft-controller", "2Gi", true),
			},
			wantErr: "PVC pvc-kafka-kraft-controller size after resize job is 2Gi but deploy parameter is 1Gi",
		},
		{
			name:          "pvc without annotation is ignored",
			replicas:      1,
			storageSize:   "1Gi",
			migrationSize: "1Gi",
			pvcs: []*corev1.PersistentVolumeClaim{
				testPVC("pvc-kafka-1", "2Gi", false),
				testPVC("pvc-kafka-kraft-controller", "2Gi", false),
			},
		},
		{
			name:          "missing pvcs are ignored",
			replicas:      1,
			storageSize:   "2Gi",
			migrationSize: "2Gi",
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			scheme := newTestScheme(t)
			cr := &kafka.Kafka{
				ObjectMeta: metav1.ObjectMeta{Name: testKafkaName, Namespace: testKafkaNamespace},
				Spec: kafka.KafkaSpec{
					Replicas:            tt.replicas,
					Storage:             kafka.Storage{Size: tt.storageSize},
					MigrationController: kafka.MigrationController{Storage: kafka.Storage{Size: tt.migrationSize}},
				},
			}
			builder := fake.NewClientBuilder().WithScheme(scheme).WithObjects(cr)
			for _, pvc := range tt.pvcs {
				builder = builder.WithObjects(pvc)
			}
			r := &KafkaReconciler{Reconciler: controllers.Reconciler{Client: builder.Build()}}

			err := r.ensureResizeJobDeployed(cr)
			if tt.wantErr == "" {
				if err != nil {
					t.Fatalf("unexpected error: %v", err)
				}
				return
			}
			if err == nil || !strings.Contains(err.Error(), tt.wantErr) {
				t.Fatalf("expected error containing %q, got %v", tt.wantErr, err)
			}
		})
	}
}

func TestReconcileFailsWithTerminalErrorOnStalePvcSize(t *testing.T) {
	tests := []struct {
		name          string
		storageSize   string
		migrationSize string
		pvcs          []*corev1.PersistentVolumeClaim
		wantMessage   string
	}{
		{
			name:          "broker pvc mismatch",
			storageSize:   "1Gi",
			migrationSize: "1Gi",
			pvcs: []*corev1.PersistentVolumeClaim{
				testPVC("pvc-kafka-1", "2Gi", true),
			},
			wantMessage: "PVC pvc-kafka-1 size after resize job is 2Gi but deploy parameter is 1Gi",
		},
		{
			name:          "kraft controller pvc mismatch",
			storageSize:   "2Gi",
			migrationSize: "1Gi",
			pvcs: []*corev1.PersistentVolumeClaim{
				testPVC("pvc-kafka-1", "2Gi", true),
				testPVC("pvc-kafka-kraft-controller", "2Gi", true),
			},
			wantMessage: "PVC pvc-kafka-kraft-controller size after resize job is 2Gi but deploy parameter is 1Gi",
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			scheme := newTestScheme(t)
			cr := &kafka.Kafka{
				ObjectMeta: metav1.ObjectMeta{Name: testKafkaName, Namespace: testKafkaNamespace},
				Spec: kafka.KafkaSpec{
					Replicas:            1,
					Storage:             kafka.Storage{Size: tt.storageSize},
					MigrationController: kafka.MigrationController{Storage: kafka.Storage{Size: tt.migrationSize}},
				},
			}
			builder := fake.NewClientBuilder().
				WithScheme(scheme).
				WithObjects(cr).
				WithStatusSubresource(&kafka.Kafka{})
			for _, pvc := range tt.pvcs {
				builder = builder.WithObjects(pvc)
			}
			c := builder.Build()
			// The fake client returns objects without TypeMeta, so an empty ApiGroup keeps
			// the API group check in Reconcile satisfied.
			r := &KafkaReconciler{Reconciler: controllers.Reconciler{
				Client: c,
				Scheme: scheme,
			}}

			_, err := r.Reconcile(context.Background(), ctrl.Request{NamespacedName: types.NamespacedName{
				Name:      testKafkaName,
				Namespace: testKafkaNamespace,
			}})
			if err == nil {
				t.Fatal("expected reconcile error")
			}
			if !errors.Is(err, reconcile.TerminalError(nil)) {
				t.Fatalf("expected terminal error, got %T: %v", err, err)
			}
			if !strings.Contains(err.Error(), tt.wantMessage) {
				t.Fatalf("expected error containing %q, got %v", tt.wantMessage, err)
			}

			stored := &kafka.Kafka{}
			if err := c.Get(context.Background(), types.NamespacedName{Name: testKafkaName, Namespace: testKafkaNamespace}, stored); err != nil {
				t.Fatal(err)
			}
			if len(stored.Status.Conditions) == 0 {
				t.Fatal("expected failed status condition to be written")
			}
			condition := stored.Status.Conditions[0]
			if condition.Status != statusFalse || condition.Type != typeFailed || !strings.Contains(condition.Message, tt.wantMessage) {
				t.Fatalf("unexpected status condition: %+v", condition)
			}
		})
	}
}
