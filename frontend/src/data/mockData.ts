
import type { Invoice, Vendor } from "../types";

export const invoices: Invoice[] = [
  {
    id: 1,
    invoiceNumber: "INV-2026-001",
    vendor: "ABC Technologies",
    date: "2026-11-20",
    amount: 24500,
    currency: "INR",
    status: "Approved",
  },
  {
    id: 2,
    invoiceNumber: "INV-2026-002",
    vendor: "Global Supplies",
    date: "2026-11-19",
    amount: 58700,
    currency: "INR",
    status: "Pending Review",
  },
  {
    id: 3,
    invoiceNumber: "INV-2026-003",
    vendor: "Tech Solutions",
    date: "2026-11-18",
    amount: 12500,
    currency: "INR",
    status: "Processing",
  },
  {
    id: 4,
    invoiceNumber: "INV-2026-004",
    vendor: "Office World",
    date: "2026-11-17",
    amount: 8900,
    currency: "INR",
    status: "Rejected",
  },
  {
    id: 5,
    invoiceNumber: "INV-2026-005",
    vendor: "ABC Technologies",
    date: "2026-11-16",
    amount: 42000,
    currency: "INR",
    status: "Approved",
  },
];

export const vendors: Vendor[] = [
  {
    id: 1,
    name: "ABC Technologies",
    email: "billing@abc.com",
    category: "IT Services",
    status: "Approved",
  },
  {
    id: 2,
    name: "Global Supplies",
    email: "accounts@global.com",
    category: "Office Supplies",
    status: "Approved",
  },
  {
    id: 3,
    name: "Tech Solutions",
    email: "finance@techsolutions.com",
    category: "Software",
    status: "Unapproved",
  },
  {
    id: 4,
    name: "Office World",
    email: "billing@officeworld.com",
    category: "Stationery",
    status: "Approved",
  },
];

export const monthlyData = [
  { month: "Jun", amount: 45000 },
  { month: "Jul", amount: 62000 },
  { month: "Aug", amount: 52000 },
  { month: "Sep", amount: 85000 },
  { month: "Oct", amount: 70000 },
  { month: "Nov", amount: 98000 },
];