CREATE FUNCTION is_overdue_exercise(
  cyber_attack_defense_exercise_management cyber_attack_defense_exercise_management
)
RETURNS boolean
LANGUAGE plpgsql
STABLE
AS $$
BEGIN
  RETURN (
    cyber_attack_defense_exercise_management.fill_status = FALSE
    AND CURRENT_DATE > cyber_attack_defense_exercise_management.fill_end_date
  );
END;
$$;
