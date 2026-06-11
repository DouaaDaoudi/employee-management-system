import { FormEvent, useEffect, useMemo, useState } from "react";

import api from "../api/axios";
import { Modal } from "../components/Modal";
import { Budget } from "../types";

export function BudgetsPage() {
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [projectId, setProjectId] = useState("");
  const [amount, setAmount] = useState(0);
  const [spent, setSpent] = useState(0);
  const [category, setCategory] = useState("");
  const [openModal, setOpenModal] = useState(false);

  const loadBudgets = async () => {
    const response = await api.get<Budget[]>("/budgets");
    setBudgets(response.data);
  };

  useEffect(() => {
    loadBudgets();
  }, []);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    await api.post("/budgets", {
      project_id: projectId,
      amount,
      spent,
      category,
    });
    setProjectId("");
    setAmount(0);
    setSpent(0);
    setCategory("");
    setOpenModal(false);
    loadBudgets();
  };

  const totals = useMemo(() => {
    return budgets.reduce(
      (acc, budget) => {
        acc.amount += budget.amount;
        acc.spent += budget.spent;
        return acc;
      },
      { amount: 0, spent: 0 }
    );
  }, [budgets]);

  return (
    <section className="grid" style={{ gap: "1rem" }}>
      <div>
        <h1>Budgets</h1>
        <p className="muted">Financial tracking by project and category.</p>
      </div>

      <div className="grid grid-cols-2">
        <article className="card">
          <p className="muted">Total Budget</p>
          <p className="kpi-value">${totals.amount.toFixed(2)}</p>
          <p className="muted">Total Spent: ${totals.spent.toFixed(2)}</p>
        </article>

        <article className="card form">
          <h3>Add Budget</h3>
          <p className="muted">Create and track budget entries from a focused modal form.</p>
          <button className="btn btn-primary" type="button" onClick={() => setOpenModal(true)}>Open Budget Form</button>
        </article>
      </div>

      <div className="grid grid-cols-2">
        {budgets.map((budget) => (
          <article key={budget.id} className="card">
            <h3>{budget.category}</h3>
            <p className="muted">Project ID: {budget.project_id}</p>
            <p className="muted">Amount: ${budget.amount.toFixed(2)}</p>
            <p className="muted">Spent: ${budget.spent.toFixed(2)}</p>
          </article>
        ))}
      </div>

      <Modal open={openModal} title="Add Budget" onClose={() => setOpenModal(false)}>
        <form className="form" onSubmit={submit}>
          <label>
            <p className="muted">Project ID</p>
            <input className="input" placeholder="Project ID" value={projectId} onChange={(e) => setProjectId(e.target.value)} required />
          </label>
          <label>
            <p className="muted">Budget Amount ($)</p>
            <input className="input" placeholder="Total allocated amount" type="number" min="0" step="0.01" value={amount} onChange={(e) => setAmount(Number(e.target.value))} required />
          </label>
          <label>
            <p className="muted">Amount Spent ($)</p>
            <input className="input" placeholder="How much is already spent" type="number" min="0" step="0.01" value={spent} onChange={(e) => setSpent(Number(e.target.value))} required />
          </label>
          <label>
            <p className="muted">Category</p>
            <input className="input" placeholder="Example: Infrastructure, Marketing" value={category} onChange={(e) => setCategory(e.target.value)} required />
          </label>
          <button className="btn btn-primary" type="submit">Save Budget</button>
        </form>
      </Modal>
    </section>
  );
}
