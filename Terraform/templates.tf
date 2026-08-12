#____________________________________________________________
#
# Templates - Server Profile Template
#____________________________________________________________

resource "intersight_server_profile_template" "server" {
  for_each          = var.server_templates
  action            = each.value.action
  description       = each.value.description
  name              = each.key
  target_platform   = each.value.target_platform
  uuid_address_type = each.value.uuid_pool_moid != "" ? "POOL" : "NONE"
  organization {
    object_type = "organization.Organization"
    moid        = var.org_moid
  }
  dynamic "uuid_pool" {
    for_each = each.value.uuid_pool_moid != "" ? [each.value.uuid_pool_moid] : []
    content {
      moid        = uuid_pool.value
      object_type = "uuidpool.Pool"
    }
  }
  dynamic "policy_bucket" {
    for_each = [for p in each.value.policy_bucket : p if p != null]
    content {
      moid        = policy_bucket.value.moid
      object_type = policy_bucket.value.object_type
    }
  }
  dynamic "tags" {
    for_each = length(each.value.tags) > 0 ? each.value.tags : var.tags
    content {
      key   = tags.value.key
      value = tags.value.value
    }
  }
}
