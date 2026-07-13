import { useEffect, useState, useRef } from "react";
import { FileItem, AlertItem } from "../types";
import { fetchFiles, fetchAlerts, uploadFile, deleteFile } from "../services/api";

export function useDashboard() {
  const [files, setFiles] = useState<FileItem[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const loadData = async (showLoadingSpinner = true) => {
    if (showLoadingSpinner) {
      setIsLoading(true);
    }
    setErrorMessage(null);
    try {
      const [filesData, alertsData] = await Promise.all([
        fetchFiles(),
        fetchAlerts(),
      ]);
      setFiles(filesData);
      setAlerts(alertsData);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка при загрузке данных");
    } finally {
      if (showLoadingSpinner) {
        setIsLoading(false);
      }
    }
  };

  const handleUpload = async (title: string, file: File) => {
    setIsSubmitting(true);
    setErrorMessage(null);
    try {
      await uploadFile(title, file);
      setShowModal(false);
      await loadData(false);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка при загрузке файла");
      throw error; // Propagate to let modal handle reset or state
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (fileId: string) => {
    if (!window.confirm("Вы уверены, что хотите удалить этот файл?")) {
      return;
    }
    setErrorMessage(null);
    try {
      await deleteFile(fileId);
      await loadData(false);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Произошла ошибка при удалении файла");
    }
  };

  // Initial load
  useEffect(() => {
    void loadData(true);
  }, []);

  // Polling logic: check if any file is still processing or uploaded
  useEffect(() => {
    const hasUnfinishedFiles = files.some(
      (file) => file.processing_status === "uploaded" || file.processing_status === "processing"
    );

    if (hasUnfinishedFiles) {
      if (!pollIntervalRef.current) {
        pollIntervalRef.current = setInterval(() => {
          void loadData(false);
        }, 5000);
      }
    } else {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    }

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    };
  }, [files]);

  return {
    files,
    alerts,
    isLoading,
    isSubmitting,
    showModal,
    errorMessage,
    setShowModal,
    setErrorMessage,
    loadData: () => void loadData(true),
    handleUpload,
    handleDelete,
  };
}
