"use client";

import { Container, Row, Col, Alert } from "react-bootstrap";
import { useDashboard } from "../hooks/useDashboard";
import { DashboardHeader } from "../components/DashboardHeader";
import { FilesTable } from "../components/FilesTable";
import { AlertsTable } from "../components/AlertsTable";
import { UploadModal } from "../components/UploadModal";

export default function Page() {
  const {
    files,
    alerts,
    isLoading,
    isSubmitting,
    showModal,
    errorMessage,
    setShowModal,
    handleUpload,
    handleDelete,
    loadData,
  } = useDashboard();

  return (
    <Container fluid className="py-4 px-4 bg-light min-vh-100">
      <Row className="justify-content-center">
        <Col xxl={10} xl={11}>
          <DashboardHeader
            onRefresh={loadData}
            onAddFile={() => setShowModal(true)}
          />

          {errorMessage && (
            <Alert variant="danger" className="shadow-sm">
              {errorMessage}
            </Alert>
          )}

          <FilesTable
            files={files}
            isLoading={isLoading}
            onDelete={handleDelete}
          />

          <AlertsTable
            alerts={alerts}
            isLoading={isLoading}
          />
        </Col>
      </Row>

      <UploadModal
        show={showModal}
        onHide={() => setShowModal(false)}
        onUpload={handleUpload}
        isSubmitting={isSubmitting}
      />
    </Container>
  );
}
