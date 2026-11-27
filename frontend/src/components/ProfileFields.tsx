import type { FieldErrors, ProfileValues } from "../lib/forms";
import { SelectField, TextArea, TextField } from "./ui/Field";

const PROGRAMMES = ["B.Tech CSE", "B.Tech CSE (AI)", "B.Tech AI & DS", "B.Tech ECE", "B.Tech Mechanical", "B.Tech Civil"];

/** The five profile inputs, shared by sign-up and "edit profile". */
export function ProfileFields({ values, errors, onChange }: {
  values: ProfileValues; errors: FieldErrors; onChange: (next: ProfileValues) => void;
}) {
  const set = (key: keyof ProfileValues) => (value: string) => onChange({ ...values, [key]: value });
  return (
    <>
      <TextField label="Full name" value={values.name} error={errors["name"]} autoComplete="name"
                 onChange={(e) => set("name")(e.target.value)} />
      <div className="grid gap-4 sm:grid-cols-[1fr_9rem]">
        <TextField label="Programme" list="programmes" value={values.programme} error={errors["programme"]}
                   onChange={(e) => set("programme")(e.target.value)} />
        <SelectField label="Year" value={values.year} error={errors["year"]} onChange={(e) => set("year")(e.target.value)}>
          <option value="">Choose</option>
          {[1, 2, 3, 4].map((y) => <option key={y} value={String(y)}>Year {y}</option>)}
        </SelectField>
      </div>
      <datalist id="programmes">{PROGRAMMES.map((p) => <option key={p} value={p} />)}</datalist>
      <TextArea label="Short bio" rows={3} value={values.bio} error={errors["bio"]} hint="Up to 280 characters."
                onChange={(e) => set("bio")(e.target.value)} />
      <TextField label="Skills" value={values.skills} error={errors["skills"]} hint="Separate with commas, e.g. Python, Graphs, React"
                 onChange={(e) => set("skills")(e.target.value)} />
    </>
  );
}
