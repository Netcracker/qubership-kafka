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

package kafkaservice

import (
	"context"
	"maps"
	"testing"

	kafkaservice "github.com/Netcracker/qubership-kafka/operator/api/v7"
	"github.com/Netcracker/qubership-kafka/operator/controllers"
	"github.com/go-logr/logr"
	corev1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/types"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/client/fake"
	"sigs.k8s.io/controller-runtime/pkg/client/interceptor"
)

func TestRemoveBackupPvcResizeAnnotation(t *testing.T) {
	const (
		pvcName      = "data-kafka-backup-daemon"
		pvcNamespace = "kafka"
	)
	tests := []struct {
		name            string
		annotations     map[string]string
		pvcExists       bool
		wantAnnotations map[string]string
		wantUpdates     int
	}{
		{
			name:        "annotation is removed and other annotations are kept",
			pvcExists:   true,
			annotations: map[string]string{"pvc-changed-by-job-from": "1Gi", "extra": "keep-me"},
			wantAnnotations: map[string]string{
				"extra": "keep-me",
			},
			wantUpdates: 1,
		},
		{
			name:            "pvc without annotation is not updated",
			pvcExists:       true,
			annotations:     map[string]string{"extra": "keep-me"},
			wantAnnotations: map[string]string{"extra": "keep-me"},
			wantUpdates:     0,
		},
		{
			name:            "pvc with nil annotations is not updated",
			pvcExists:       true,
			annotations:     nil,
			wantAnnotations: nil,
			wantUpdates:     0,
		},
		{
			name:        "missing pvc does not fail",
			pvcExists:   false,
			wantUpdates: 0,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			scheme := runtime.NewScheme()
			if err := corev1.AddToScheme(scheme); err != nil {
				t.Fatal(err)
			}
			updates := 0
			builder := fake.NewClientBuilder().
				WithScheme(scheme).
				WithInterceptorFuncs(interceptor.Funcs{
					Update: func(ctx context.Context, c client.WithWatch, obj client.Object, opts ...client.UpdateOption) error {
						updates++
						return c.Update(ctx, obj, opts...)
					},
				})
			if tt.pvcExists {
				pvc := &corev1.PersistentVolumeClaim{
					ObjectMeta: metav1.ObjectMeta{
						Name:        pvcName,
						Namespace:   pvcNamespace,
						Annotations: tt.annotations,
					},
				}
				builder = builder.WithObjects(pvc)
			}
			c := builder.Build()
			reconciler := &ReconcileBackupDaemon{
				cr: &kafkaservice.KafkaService{
					ObjectMeta: metav1.ObjectMeta{Name: "kafka", Namespace: pvcNamespace},
				},
				reconciler: &KafkaServiceReconciler{
					Reconciler: controllers.Reconciler{Client: c},
				},
				logger: logr.Discard(),
			}

			if err := reconciler.removeBackupPvcResizeAnnotation(); err != nil {
				t.Fatalf("unexpected error: %v", err)
			}
			if updates != tt.wantUpdates {
				t.Fatalf("expected %d updates, got %d", tt.wantUpdates, updates)
			}

			stored := &corev1.PersistentVolumeClaim{}
			err := c.Get(context.Background(), types.NamespacedName{Name: pvcName, Namespace: pvcNamespace}, stored)
			if !tt.pvcExists {
				if !errors.IsNotFound(err) {
					t.Fatalf("expected not found, got %v", err)
				}
				return
			}
			if err != nil {
				t.Fatal(err)
			}
			if !maps.Equal(stored.Annotations, tt.wantAnnotations) {
				t.Fatalf("annotations = %v, want %v", stored.Annotations, tt.wantAnnotations)
			}
		})
	}
}
