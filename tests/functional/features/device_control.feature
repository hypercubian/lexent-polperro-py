Feature: Device control
  As a user of the Polperro library
  I want to control my dehumidifier programmatically
  So that I can automate home humidity management

  Scenario: Read device state
    Given a connected Polperro device
    When I request the device state
    Then I receive a valid DeviceState with humidity readings

  Scenario: Set target humidity
    Given a connected Polperro device
    When I set the target humidity to 50
    Then the device accepts the command

  Scenario: Change operating mode
    Given a connected Polperro device
    When I set the mode to LAUNDRY
    Then the device accepts the command

  Scenario: Invalid humidity is rejected
    Given a Polperro client
    When I set the target humidity to 90
    Then a ValueError is raised
