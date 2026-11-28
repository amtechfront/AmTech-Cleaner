// Lugares onde o avatar pode ficar: "lateral" (menu) e "hub" (centro do painel em orbita).
const slots = {};
export const registrarSlot = (nome, el) => {
  if (el) slots[nome] = el;
  else delete slots[nome];
};
export const obterSlot = (nome) => slots[nome];
