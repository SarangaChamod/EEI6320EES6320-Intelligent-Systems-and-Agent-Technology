# Relationships

- `districts 1:N incidents`: each incident belongs to one district.
- `districts 1:N resources`: each resource inventory record belongs to one district.
- `incidents 1:N resource_allocations` and `resources 1:N resource_allocations`: allocations join incidents and resources.
- `incidents 1:N backup_resource_requests`: requests are made for a specific incident.
- `districts 1:N backup_resource_requests` twice: one requesting district and one providing district.
- `resources 1:N backup_resource_requests`: each request identifies the requested resource type/inventory record.

All foreign keys use `ON DELETE RESTRICT` so incident and allocation history cannot be removed accidentally by deleting a parent district, resource, or incident.
